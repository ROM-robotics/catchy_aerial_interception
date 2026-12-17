import argparse
import glob
import sys
from enum import IntEnum
from pathlib import Path
import pandas as pd
from pyulog import ULog


DEFAULT_ULG_SOURCE = Path.home() / "Desktop" / "PX4-Autopilot"


class ExitCode(IntEnum):
    COMPLETE = 0
    CONVERSION_ERROR = 1
    CANCELLED = 3
    NO_INPUT = 4


def resolve_source_directories(source_patterns):
    directories = []
    for pattern in source_patterns:
        if any(ch in pattern for ch in "*?["):
            matched = [Path(p) for p in sorted(glob.glob(pattern)) if Path(p).is_dir()]
            directories.extend(matched)
        else:
            directories.append(Path(pattern))
    return directories


def convert_ulg_to_csv(source_patterns, destination_path=".") -> ExitCode:
    source_dirs = resolve_source_directories(source_patterns)
    dest_dir = Path(destination_path)

    ulg_files = []
    for directory in source_dirs:
        if not directory.exists():
            print(f"Source directory does not exist: {directory}")
            continue
        if not directory.is_dir():
            print(f"Source path is not a directory: {directory}")
            continue
        found = [path for path in directory.rglob("*.ulg") if path.is_file()]
        if not found:
            found = [path for path in directory.glob("*.ulg") if path.is_file()]
        ulg_files.extend(sorted(found))

    # Keep deterministic order and avoid duplicates when overlapping sources are given.
    seen = set()
    unique_ulg_files = []
    for path in ulg_files:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        unique_ulg_files.append(path)
    ulg_files = unique_ulg_files

    if not ulg_files:
        print("No .ulg files found in the selected source.")
        return ExitCode.NO_INPUT

    print(f"Number of .ulg files found: {len(ulg_files)}\n")

    result = ExitCode.COMPLETE
    for file_path in ulg_files:
        try:
            print(f"Processing: {file_path} ...")
            ulg = ULog(str(file_path))
            if not ulg.data_list:
                print(f"Error ({file_path.name}): No datasets to export.", file=sys.stderr)
                result = ExitCode.CONVERSION_ERROR
                continue

            # မူရင်း file name (extension မပါ) ကို base name အဖြစ်ယူခြင်း
            base_name = file_path.stem
            output_dir = dest_dir / f"{base_name}_csvs"
            output_dir.mkdir(parents=True, exist_ok=True)

            # မူရင်း ulg ထဲမှာပါတဲ့ data datasets (topics) တိုင်းကို loop ပတ်ထုတ်ခြင်း
            for data in ulg.data_list:
                # topic နာမည်ကို file name အဖြစ်သုံးရန် (slash များကို underscore သို့ပြောင်းခြင်း)
                topic_name = data.name.replace('/', '_')
                csv_filename = output_dir / f"{topic_name}.csv"

                # data များကို pandas DataFrame သို့ပြောင်းပြီး CSV ထုတ်ခြင်း
                df = pd.DataFrame(data.data)
                df.to_csv(csv_filename, index=False)

            print(f"Exported CSV files for {file_path.name} to {output_dir}")

        except Exception as e:
            print(f"Error converting {file_path.name}: {e}", file=sys.stderr)
            result = ExitCode.CONVERSION_ERROR

    return result


def parse_args():
    parser = argparse.ArgumentParser(
        description="Convert .ulg files from source directory/directories to CSV folders in destination."
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help=(
            "Optional positional paths: [source] [destination]. "
            f"Defaults to source '{DEFAULT_ULG_SOURCE}' and destination '.'"
        ),
    )
    parser.add_argument(
        "-s", "--source",
        dest="source_opt",
        nargs="+",
        help=(
            "Source directory or glob pattern (e.g. 'logs/*/'). "
            f"Default: '{DEFAULT_ULG_SOURCE}'"
        ),
    )
    parser.add_argument(
        "-d", "--destination",
        dest="dest_opt",
        help="Destination directory (default: '.')",
    )
    args = parser.parse_args()

    default_source = str(DEFAULT_ULG_SOURCE)
    if args.source_opt:
        sources = args.source_opt
        destination = args.dest_opt or (args.paths[0] if args.paths else ".")
    elif len(args.paths) == 0:
        sources = [default_source]
        destination = "."
    elif len(args.paths) == 1:
        sources = [args.paths[0]]
        destination = args.dest_opt or "."
    else:
        # 2+ positional args: supports `script.py src dst` and shell-expanded `script.py logs/*/ dst`
        sources = args.paths[:-1]
        destination = args.dest_opt or args.paths[-1]

    return sources, destination


if __name__ == "__main__":
    sources, destination = parse_args()
    raise SystemExit(convert_ulg_to_csv(sources, destination))
