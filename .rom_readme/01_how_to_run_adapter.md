# $\color{#00c853}{\text{MuJoCo နှင့် PX4 adapter အသုံးပြုနည်း}}$

`src/mujoco_4-1-2_px4_1-17_sim` သည် ROS 2 မလိုသော Python adapter ဖြစ်သည်။
MuJoCo ↔ adapter ↔ MAVLink TCP `4560` ↔ PX4 ဖြင့် ဆက်သွယ်သည်။
Adapter တစ်ခုတည်းအတွက် `colcon build` နှင့် DDS Agent မလိုပါ။

## $\color{red}{\text{၁။ ပြင်ဆင်ပြီးသောအချက်များ}}$

2026-12-13 တွင် ဒီ project layout အတွက် အောက်ပါပြင်ဆင်ချက်များ လုပ်ထားသည်။

| အစိတ်အပိုင်း | လက်ရှိလုပ်ဆောင်ပုံ |
|---|---|
| Catchy config | `../models/box_frame_catchy_drone.xml` ကို သုံးသည် |
| Catchy yaw authority | Rotor reaction torque gear ကို `+0.05`, `-0.05`, `-0.05`, `+0.05` ဖြင့် ဖြည့်ထားသည် |
| Launcher default | Config မပေးလျှင် simulation root ရှိ `configs/catchy.json` ကို သုံးသည် |
| Python interpreter | `PYTHON_BIN` override၊ simulation `.venv`၊ repo `.venv`၊ `python3` အစဉ်လိုက် ရှာသည် |
| Viewer | လက်ရှိ `sitl_transport.py --viewer` ကို သုံးသည် |
| Runtime | Run တိုင်းအတွက် သီးခြား directory၊ model parameter export၊ compatibility check လုပ်သည် |
| Default XML | `models/box_frame_catchy_drone.xml` ကို ရှာသည် |
| Package imports | `hover_test` အပါအဝင် package module အဖြစ် import လုပ်နိုင်သည် |
| Tests | Package imports၊ model paths၊ initial pose၊ rotor visuals tests များကို လက်ရှိ model နှင့် ကိုက်ညီအောင် ပြင်ထားသည် |
| tmuxinator | ဒီ repo ကို ညွှန်းပြီး session name သည် `catchy_adapter` ဖြစ်သည် |
| Requirements | MuJoCo `4.1.0`၊ NumPy `2.4.6`၊ PyMAVLink `2.4.50` ကို pin ထားသည် |

Folder အမည် `4-1-2` ကို dependency version ဟု မယူပါနှင့်။ လက်ရှိ environment နှင့်
စမ်းသပ်ထားသော MuJoCo version သည် `4.1.0` ဖြစ်သည်။
Yaw coefficient `0.05 m` သည် simulation အတွက်ဖြစ်ပြီး physical motor measurement မဟုတ်ပါ။
Catchy compiled mass သည် ခန့်မှန်း `4.3003 kg`၊ initial Z သည် `1.2 m`၊
hover throttle သည် `0.7031` ဖြစ်သည်။ Disarmed ဖြစ်ချိန် Z `0.222 m` ဝန်းကျင်သို့ ကျဆင်း၍ ground ပေါ်တွင် နားသည်။

## $\color{red}{\text{၂။ Directory နှင့် dependencies}}$

```text
catchy_aerial_interception/
├── .tmuxinator/02_catchy_only/01_catchy_only.yml
└── src/mujoco_4-1-2_px4_1-17_sim/
    ├── .venv/
    ├── requirements.txt
    ├── rom_px4_mujoco_adapter/
    │   ├── run_px4_sitl.sh
    │   ├── sitl_transport.py
    │   ├── drone_adapter.py
    │   ├── px4_contract.py
    │   └── hover_test.py
    ├── configs/{catchy,hexacopter}.json
    ├── models/box_frame_catchy_drone.xml
    ├── examples/hexacopter.xml
    ├── tools/check_sitl_connection.py
    └── tests/
```

PX4 checkout default သည် `$HOME/Desktop/PX4-Autopilot` ဖြစ်ပြီး
`build/px4_sitl_default/bin/px4` ရှိရမည်။ နေရာမတူလျှင် `PX4_DIRECTORY` ကို absolute path ပေးပါ။
Launcher နှင့် standalone `px4_contract.py` နှစ်ခုလုံးက ဒီ variable ကို လက်ခံသည်။

Project `.venv` ရှိပြီးသားဖြစ်သည်။ စက်အသစ်အတွက် `uv` ရှိပြီးသားဆို အောက်ပါအတိုင်း setup လုပ်ပါ။

```bash
# Environment setup
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
SIM_DIR="$PWD/src/mujoco_4-1-2_px4_1-17_sim"
uv venv --python 3.11 "$SIM_DIR/.venv"
source "$SIM_DIR/.venv/bin/activate"
uv pip install --python "$SIM_DIR/.venv/bin/python" -r "$SIM_DIR/requirements.txt"
python -c 'import sys, mujoco, numpy, pymavlink; print(sys.version); print("MuJoCo", mujoco.__version__); print("NumPy", numpy.__version__); print("PyMAVLink", pymavlink.__version__)'
deactivate
```

Repo rules တွင် ဖော်ပြသော `clear_outputs_directory` script သည် project တွင် မပါပါ။
အောက်ပါ commands တွင် `mktemp` ဖြင့် output အသစ်ယူထားသဖြင့် ယခင် results မဖျက်ပါ။

JSON `model_path` သည် JSON ဖိုင်တည်နေရာမှ relative ဖြစ်သည်။
CLI `--config`, `--model`, `--output-dir` paths သည် command ခေါ်သည့် directory မှ relative ဖြစ်ပြီး
launcher က PX4 directory သို့ မပြောင်းမီ absolute paths ပြောင်းပေးသည်။
`PYTHON_BIN`, `PX4_DIRECTORY`, `PX4_RUN_DIRECTORY` ကို absolute paths ပေးရန် အကြံပြုသည်။

## $\color{red}{\text{၃။ Model နှင့် PX4 compatibility စစ်ခြင်း}}$

```bash
# CLI: model parameters and local PX4 contract
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
SIM_DIR="$PWD/src/mujoco_4-1-2_px4_1-17_sim"
source "$SIM_DIR/.venv/bin/activate"
AUDIT_DIR="$(mktemp -d /tmp/catchy_adapter_audit_XXXXXX)"
python "$SIM_DIR/rom_px4_mujoco_adapter/drone_adapter.py" \
  --config "$SIM_DIR/configs/catchy.json" --px4-params "$AUDIT_DIR/adapter.env"
python "$SIM_DIR/rom_px4_mujoco_adapter/px4_contract.py" \
  --px4-dir "$HOME/Desktop/PX4-Autopilot" \
  --config "$SIM_DIR/configs/catchy.json" --output "$AUDIT_DIR/compatibility.json"
printf 'Audit directory: %s\n' "$AUDIT_DIR"
deactivate
```

`compatible: true`, `errors: []` ဖြစ်ရမည်။ Local PX4 source နှင့် binary build revision
မတူသော warning ရှိနိုင်သည်။ ဒါသည် source/build metadata check ဖြစ်ပြီး flight သို့မဟုတ်
live ROS 2/DDS validation မဟုတ်ပါ။ Hexacopter အတွက် config ကို `hexacopter.json` ပြောင်းပါ။

## $\color{red}{\text{၄။ Headless နှင့် viewer run ခြင်း}}$

ယခင် simulation ကို ရပ်ပြီးမှ စမ်းပါ။ PX4 က bind လုပ်သော TCP `4560`၊ UDP `18570`, `14580`
သုံးနေပြီးသားဆို launcher သည် ရပ်မည်။ UDP `14540` က offboard ရဲ့ remote port ဖြစ်ပြီး
checker က နားထောင်သောကြောင့် ဒီစစ်ဆေးမှုထဲ မပါပါ။ ဒီ commands များသည် အလိုအလျောက်
arm/takeoff မလုပ်ပါ။

```bash
# CLI: 20-second headless Catchy run
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
SIM_DIR="$PWD/src/mujoco_4-1-2_px4_1-17_sim"
source "$SIM_DIR/.venv/bin/activate"
export PX4_DIRECTORY="$HOME/Desktop/PX4-Autopilot"
export PX4_RUN_DIRECTORY="$(mktemp -d /tmp/catchy_sitl_XXXXXX)"
printf 'Runtime directory: %s\n' "$PX4_RUN_DIRECTORY"
bash "$SIM_DIR/rom_px4_mujoco_adapter/run_px4_sitl.sh" \
  --seconds 20 > "$PX4_RUN_DIRECTORY/px4.log" 2>&1
deactivate
```

```bash
# GUI: Catchy viewer
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
SIM_DIR="$PWD/src/mujoco_4-1-2_px4_1-17_sim"
source "$SIM_DIR/.venv/bin/activate"
export PX4_DIRECTORY="$HOME/Desktop/PX4-Autopilot"
export PX4_RUN_DIRECTORY="$(mktemp -d /tmp/catchy_viewer_XXXXXX)"
bash "$SIM_DIR/rom_px4_mujoco_adapter/run_px4_sitl.sh" --viewer
deactivate
```

### $\color{cyan}{\text{Follow camera အသုံးပြုခြင်း}}$

`--viewer` နှင့် `test_trials` တွင် မူလ side panels မပါသော flight viewer ကို
သုံးသည်။ ဘယ်ဘက်အပေါ်ရှိ **Follow Camera: OFF** ခလုတ်ကို နှိပ်လျှင် **ON** ဖြစ်ပြီး
လက်ရှိ drone အနောက် `6 m`၊ အပေါ် `3 m` မှ လိုက်ကြည့်သည်။ Drone ၏ heading
အတိုင်း camera လှည့်ပြီး roll/pitch လှုပ်ရှားမှုကို မလိုက်စောင်းစေဘဲ horizon ကို
တည်ငြိမ်အောင် ထားသည်။

| Control | လုပ်ဆောင်ချက် |
|---|---|
| Follow Camera ခလုတ် / `F` | Follow ဖွင့်/ပိတ်၊ စစချင်း OFF |
| Mouse wheel | Zoom၊ Follow ON တွင် နောက်ဘက်နှင့် အပေါ်ဘက် အကွာအဝေးကို အချိုးတူ ပြောင်းသည် |
| Left drag | Follow OFF တွင် camera လှည့်ကြည့်သည် |
| Right drag | Follow OFF တွင် camera ရွှေ့ကြည့်သည် |
| `R` | Follow ပိတ်ပြီး မူလမြင်ကွင်း ပြန်ထားသည် |
| `Esc` / window close | Viewer နှင့် simulation ကို ရပ်သည် |

Follow ပိတ်လိုက်လျှင် လက်ရှိ camera နေရာမှ mouse ဖြင့် ဆက်ကြည့်နိုင်သည်။
Physics နှင့် MAVLink stepping သည် drawing loop မှ သီးခြား thread တွင် အလုပ်လုပ်၍
window ကို minimize လုပ်ထားစဉ်လည်း simulation ဆက်လည်သည်။

Unit tests `89` ခုနှင့် virtual-display GUI controls/tracking စမ်းသပ်မှု အောင်ထားသည်။
Viewer အသစ်ဖြင့် သီးခြား PX4/QGC `180 s` flight/connection regression လည်း အောင်သည်။
GUI tracking စမ်းသပ်မှုတွင် ရွေ့ပြီး yaw လှည့်သော kinematic drone ကို သုံးထားသည်။
[စမ်းသပ်သက်သေနှင့် scope](../src/mujoco_4-1-2_px4_1-17_sim/validation/2026-12-14/follow-camera-validation.json)
နှင့် [Follow ON မြင်ကွင်း](../src/mujoco_4-1-2_px4_1-17_sim/validation/2026-12-14/follow-camera-on.png)
ကို ကြည့်နိုင်သည်။

Viewer ပိတ်ခြင်း သို့မဟုတ် `Ctrl+C` ဖြင့် ရပ်ပါ။ Viewer mode တွင် `--seconds` ဖြင့်
အလိုအလျောက် မရပ်ပါ။ Launcher သည် သူစထားသော bridge နှင့် PX4 processes များကို ပိတ်ပေးသည်။
Hexacopter အတွက် `--config "$SIM_DIR/configs/hexacopter.json"` ထည့်ပါ။
ယခင် `--generic`, `--generic-hover-test` flags များကိုလည်း ဆက်သုံးနိုင်သည်။
`--help` သည် PX4 ကို မစဘဲ options များကို ပြသည်။

## $\color{red}{\text{၅။ Automated flight test}}$

ဒီ test သည် local PX4 SITL ကို arm၊ takeoff၊ hover၊ disturbance recovery၊ land/disarm လုပ်သည်။
UDP `14540` ကို သုံးသော QGC checker / MAVSDK listener နှင့် တစ်ပြိုင်နက် မစမ်းပါနှင့်။

```bash
# Test: Catchy hover, 1 N disturbance recovery, land/disarm
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
SIM_DIR="$PWD/src/mujoco_4-1-2_px4_1-17_sim"
source "$SIM_DIR/.venv/bin/activate"
export PX4_DIRECTORY="$HOME/Desktop/PX4-Autopilot"
export PX4_RUN_DIRECTORY="$(mktemp -d /tmp/catchy_hover_XXXXXX)"
printf 'Flight outputs: %s\n' "$PX4_RUN_DIRECTORY"
bash "$SIM_DIR/rom_px4_mujoco_adapter/run_px4_sitl.sh" \
  --hover-test --hover-seconds 30 --disturbance-newtons 1 \
  --output-dir "$PX4_RUN_DIRECTORY" > "$PX4_RUN_DIRECTORY/px4.log" 2>&1
deactivate
```

Baseline အတွက် `--disturbance-newtons 0` သုံးပါ။ Hexacopter အတွက်
`--config "$SIM_DIR/configs/hexacopter.json"` ထည့်ပါ။
`--output-dir` မပေးလျှင် hover results ကို launcher ၏ runtime directory ထဲ ရေးသည်။
`px4.log` ကို output directory တူတူသို့ redirect လုပ်ခြင်းက PX4 listener diagnostics ကို ပြန်ဖတ်နိုင်စေသည်။

`compatibility.json`, `adapter.env`, `model.json`, `px4.log`, `metrics.json`,
`trajectory.csv`, `uorb_snapshot.txt` တို့ကို စစ်ပါ။ `metrics.json` တွင် `passed: true`,
`failure: null`, `completed_land_and_disarm: true` ဖြစ်ရမည်။
Hover/recovery limits သည် altitude error `0.20 m`၊ horizontal error `0.25 m`၊
tilt `5°`၊ speed `0.30 m/s` ဖြစ်သည်။ Recovery ကို disturbance ပြီး နောက်ဆုံး ၅ စက္ကန့်မှ တိုင်းသည်။

## $\color{red}{\text{၆။ Unit နှင့် launcher regression tests}}$

```bash
# Test: full suite; no running PX4 or GUI required
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
SIM_DIR="$PWD/src/mujoco_4-1-2_px4_1-17_sim"
source "$SIM_DIR/.venv/bin/activate"
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s "$SIM_DIR/tests" -v
bash -n "$SIM_DIR/rom_px4_mujoco_adapter/run_px4_sitl.sh"
deactivate
```

Launcher regression tests သည် fake PX4/interpreter နှင့် သီးခြား directory ကို သုံးသည်။
Default config၊ local venv၊ viewer routing၊ spaces ပါသော relative paths၊ hover output
နှင့် PX4 မရှိဘဲ help ပြနိုင်မှုတို့ကို စစ်သည်။ Live flight validation ကို အခန်း ၅ အတိုင်း သီးခြားလုပ်ရသည်။

## $\color{red}{\text{၇။ tmux နှင့် QGC}}$

```bash
# GUI: tmux simulation and QGC
cd ~/Desktop/Git/catchy_aerial_interception
export PX4_DIRECTORY="$HOME/Desktop/PX4-Autopilot"
export QGC_EXECUTABLE="$HOME/Documents/QGroundControl-x86_64.AppImage"
tmuxinator start -p .rom_tmuxinator/02_catchy_only/01_catchy_only.yml
```

Session သည် `catchy_adapter`၊ windows များသည် `CatchyDrone`, `qgc` ဖြစ်သည်။
QGC executable နေရာမတူလျှင် `QGC_EXECUTABLE` ပြောင်းပါ။ Simulation က Catchy ကို default သုံးသည်။

```bash
# Test: existing tmux session, QGC heartbeat and actuator connection
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
SIM_DIR="$PWD/src/mujoco_4-1-2_px4_1-17_sim"
source "$SIM_DIR/.venv/bin/activate"
CONNECTION_LOG_DIR="$(mktemp -d /tmp/catchy_connection_XXXXXX)"
python "$SIM_DIR/tools/check_sitl_connection.py" \
  --seconds 60 --startup-timeout 30 --session catchy_adapter \
  --connection udpin:127.0.0.1:14540 \
  --px4-mavlink "$HOME/Desktop/PX4-Autopilot/build/px4_sitl_default/bin/px4-mavlink" \
  --log-directory "$CONNECTION_LOG_DIR"
printf 'Connection logs: %s\n' "$CONNECTION_LOG_DIR"
deactivate
```

Checker သည် QGC ၏ UDP `14550` socket ကို မယူဘဲ offboard UDP `14540` မှ နားထောင်သည်။
PASS ဖြစ်ရန် PX4 heartbeat၊ attitude telemetry၊ `MAV_SYS_ID` response၊
QGC heartbeat နှင့် actuator stream အားလုံး လိုသည်။ QGC မဖွင့်လျှင် မအောင်ပါ။

`test_trials` သည် ယခု QGC manual input ရောက်မှ `READY` ပြသည်။ `READY` ပြပြီးမှ
arm/takeoff လုပ်ပါ။ `check_sitl_connection.py` ကို သီးခြား run လျှင်
`--require-manual-input` ဖြင့် manual check ကို ဖွင့်နိုင်သည်။
ဒီ PASS သည် Hold → Position ပြောင်းနိုင်မှုကို အလိုအလျောက် မစမ်းပါ။
Takeoff ပြတ်တောက်ခြင်း၊ Position mode ပြောင်းမရခြင်းအတွက်
[QGC startup ပြင်ဆင်ချက်နှင့် ပြန်စစ်နည်း](03_position_mode_diagnosis.md) ကို ကြည့်ပါ။
လက်ရှိ tmux QGC pane သည် `.rom_scripts/run_qgc` ဖြင့် PX4 startup parameter
updates ငြိမ်ပြီးမှ QGC ဖွင့်သည်။ `QSG_NO_VSYNC=1` ကိုလည်း default ထည့်ထားသည်။
Manual check ဖွင့်ထားလျှင် checker က QGC input မစမီ parameter probe မပို့ပါ။

```bash
# CLI: stop the simulation session
cd ~/Desktop/Git/catchy_aerial_interception
tmux kill-session -t catchy_adapter
```

## $\color{red}{\text{၈။ စမ်းသပ်ရလဒ်များ}}$

စမ်းသပ်ထားသော environment သည် Python `3.11.18`၊ MuJoCo `4.1.0`၊ NumPy `2.4.6`၊
PyMAVLink `2.4.50` ဖြစ်သည်။ Installed packages ၁၁ ခု၏ dependency check အောင်သည်။

| စစ်ဆေးမှု | ရလဒ် |
|---|---|
| Unit + launcher regression tests | **၇၂ ခုလုံး PASS** |
| Python syntax / launcher syntax / tmux YAML | PASS |
| Catchy default headless run | ၂၀ စက္ကန့်၊ live actuator stream ရ၊ exit code 0 |
| Catchy baseline | ၃၀ စက္ကန့် hover၊ land/disarm၊ exit code 0 |
| Catchy 1 N disturbance | ၃၀ စက္ကန့် hover + recovery + land/disarm၊ exit code 0 |
| Hexacopter 1 N disturbance | Nominal hover နှင့် land/disarm အောင်၊ **recovery FAIL**၊ exit code 1 |
| Viewer | Xvfb virtual display ပေါ်တွင် live actuator stream ရ၊ SIGTERM ပြီး bridge/PX4 cleanup အောင် |
| QGC + tmux live check / ROS 2 + DDS runtime | မစမ်းထား |

အောက်ပါ values များသည် သက်ဆိုင်ရာ measurement window ၏ အများဆုံး error ဖြစ်သည်။

| Model / window | Altitude error (m) | Horizontal error (m) | Tilt (°) | Speed (m/s) | ရလဒ် |
|---|---:|---:|---:|---:|---|
| Catchy baseline hover | 0.0137 | 0.1423 | 0.1259 | 0.0235 | PASS |
| Catchy disturbance hover | 0.0135 | 0.1497 | 0.1613 | 0.0329 | PASS |
| Catchy recovery | 0.0055 | 0.1511 | 0.1332 | 0.0231 | PASS |
| Hexacopter hover | 0.0226 | 0.2384 | 0.1299 | 0.0237 | PASS |
| Hexacopter recovery | 0.0225 | 0.3896 | 5.2165 | 0.4985 | **FAIL** |

Hexacopter flight log တွင် yaw drift တွေ့ထားပြီး recovery window တွင် သတ်မှတ်ထားသော
horizontal error၊ tilt၊ speed limits မပြည့်ပါ။ ဒီ example အတွက် disturbance recovery
ကို validated ဖြစ်သည်ဟု မယူပါနှင့်။ Test limits ကို လျှော့မထားပါ။
Catchy ၏ baseline နှင့် disturbance recovery ကတော့ သတ်မှတ်ချက်များအတွင်း အောင်ထားသည်။

PX4 source သည် `v1.17.0-23-g505a10dabb`၊ binary build metadata သည်
`v1.17.0-20-gdd6c361cf7` ဖြစ်သည်။ Runtime ရလဒ်များသည် ဒီ built binary အတွက်ဖြစ်သည်။

[Validation summary](../src/mujoco_4-1-2_px4_1-17_sim/validation/2026-12-13/summary.json)၊
[unit test log](../src/mujoco_4-1-2_px4_1-17_sim/validation/2026-12-13/unit-tests.txt) နှင့်
[Catchy recovery metrics](../src/mujoco_4-1-2_px4_1-17_sim/validation/2026-12-13/catchy_disturbance.metrics.json)
တို့ကို repo ထဲတွင် သိမ်းထားသည်။ အခြား metrics နှင့် compatibility reports များကိုလည်း
အဲဒီ validation directory ထဲတွင် ကြည့်နိုင်သည်။
Full flight logs၊ trajectory CSV နှင့် uORB snapshots များသည်
`/tmp/catchy_adapter_flight_BPZPnd/` အောက်ရှိ scenario directories များတွင် ရှိသည်။
