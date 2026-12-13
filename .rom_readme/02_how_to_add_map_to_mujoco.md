# $\color{#00c853}{\text{MuJoCo တွင် Yangon map ထည့်သွင်းနည်း}}$

`bash test_trials` run သည့်အခါ Catchy drone အောက်တွင်
`.rom_submodules/map2sim/open_street/yangon_sim_square.png` မြေပုံကို ပြရန်
လက်ရှိ Catchy XML ထဲ၌ texture၊ material နှင့် map geometry ထည့်ရမည်။
GPS တည်နေရာပါ ကိုက်စေရန် `.tmuxinator.yml` တွင် PX4 home origin ကို သတ်မှတ်ရမည်။

အောက်ပါ XML နှင့် YAML ပြင်ဆင်ချက်များကို လက်ရှိ code တွင် ထည့်ပြီးဖြစ်သည်။
အခန်း ၅ အတိုင်း load check နှင့် `test_trials` ကို run နိုင်သည်။
အခန်း ၆ ရှိ မြေပုံတစ်ခုလုံးကို ကြည့်သည့် camera ပြင်ဆင်ချက်သည် optional အဖြစ် ဆက်ထားသည်။

## $\color{red}{\text{၁။ မည်သည့်ဖိုင်ကို ပြင်ရမည်}}$

လက်ရှိ startup အစဉ်သည် အောက်ပါအတိုင်းဖြစ်သည်။

```text
test_trials
  → repo root ရှိ .tmuxinator.yml
  → run_px4_sitl.sh --viewer
  → configs/catchy.json
  → models/box_frame_catchy_drone.xml
  → sitl_transport.py ၏ MuJoCo viewer
```

Paths များသည် `src/mujoco_4-1-2_px4_1-17_sim/` အောက်မှ ဖြစ်သည်။
`test_trials` က root `.tmuxinator.yml` ကို တိုက်ရိုက်သုံးသဖြင့်
`.tmuxinator/` အောက်ရှိ အခြား YAML ကိုသာ ပြင်လျှင် ဒီ test အပေါ် မသက်ရောက်ပါ။
လက်ရှိ `.tmuxinator.yml` သည် `.rom_tmuxinator/02_catchy_only/01_catchy_only.yml` သို့
ညွှန်းသော symlink ဖြစ်သည်။ Root ဖိုင်မှတစ်ဆင့် ပြင်ထားသော origin settings များကို
အဲဒီ target YAML တွင် သိမ်းထားသည်။

| ဖိုင် | ပြင်ဆင်ရန် |
|---|---|
| `src/mujoco_4-1-2_px4_1-17_sim/models/box_frame_catchy_drone.xml` | Map texture၊ material၊ visual geometry နှင့် camera clipping ထည့်ရန် |
| `.tmuxinator.yml` | CatchyDrone pane တွင် GPS origin သတ်မှတ်ရန် |
| `src/mujoco_4-1-2_px4_1-17_sim/rom_px4_mujoco_adapter/sitl_transport.py` | မြေပုံတစ်ခုလုံးကို အစမှမြင်လိုမှ camera ပြင်ရန်၊ ပုံမှန် drone အနီးမြင်ကွင်းအတွက် မလို |

လက်ရှိ `catchy.json` က ဒီ XML ကို ညွှန်းပြီးသားဖြစ်၍ config ပြင်ရန် မလိုပါ။
ဒီနည်းဖြင့် XML ပြင်လျှင် ဒီ model ကိုသုံးသည့် standalone viewer နှင့် hover test တွင်လည်း map ပါလာမည်။

## $\color{red}{\text{၂။ Map အရွယ်အစားနှင့် GPS origin}}$

ဒီဥပမာတွင် waypoint demo ၏ ROM DYNAMICS OFFICE origin ကို သုံးမည်။

| အချက် | တန်ဖိုး |
|---|---:|
| Origin latitude | `16.852642` |
| Origin longitude | `96.183950` |
| Origin altitude | `50 m MSL`၊ လက်ရှိ launcher default ကို ဆက်သုံးထားခြင်း |
| MuJoCo X | East၊ မီတာ |
| MuJoCo Y | North၊ မီတာ |
| MuJoCo Z | Up၊ local ground ကို `0` သတ်မှတ်ခြင်း |

`build_sim_texture_from_open_street.py` ရှိ PNG ထုတ်လုပ်သည့် bounds များမှာ—

| Boundary | တန်ဖိုး |
|---|---:|
| South latitude | `16.807570902636` |
| North latitude | `16.863149366700` |
| West longitude | `96.136897991057` |
| East longitude | `96.194965159431` |

လက်ရှိ adapter ရှိ `frame_conversion.py` ၏ conversion သည်
`R = 6378137 m` နှင့် origin latitude ကို သုံးသည့် local approximation ဖြစ်သည်။
Map ကိုလည်း ဒီ conversion နှင့်တူအောင် နေရာချထားမည်။

```text
x_east  = R × radians(longitude − origin_longitude) × cos(radians(origin_latitude))
y_north = R × radians(latitude − origin_latitude)

map_center_x = (west_x + east_x) / 2
map_center_y = (south_y + north_y) / 2
map_half_x   = (east_x − west_x) / 2
map_half_y   = (north_y − south_y) / 2
```

အထက်ပါ origin နှင့် bounds အတွက် ရလဒ်များမှာ—

| MuJoCo အချက် | မီတာ |
|---|---:|
| Map center X | `-1919.659775` |
| Map center Y | `-1923.808449` |
| Map half-size X | `3093.200679` |
| Map half-size Y | `3093.483159` |

Map အလယ်ဗဟိုနှင့် drone spawn origin သည် မတူပါ။ Drone ကို `(0, 0, 1.2)` မှာ
ဆက်စထားပြီး မြေပုံ၏ office တည်နေရာနှင့် ကိုက်အောင် map ကို offset ပေးခြင်းဖြစ်သည်။
Origin သို့မဟုတ် PNG bounds ပြောင်းလျှင် ဒီ `pos`၊ `size` များကို ပြန်တွက်ရမည်။

Waypoint demo ၏ WGS84 ellipsoid/mid-latitude calculation နှင့် adapter တွက်ပုံ
အနည်းငယ်ကွာသည်။ Demo XML ထဲက `-1827.89 -1830.87` offset ကို ဒီနေရာသို့ မကူးပါနှင့်။
PNG သည် ဖော်ပြထားသော bounds မှ ထုတ်ထားခြင်းဖြစ်ရမည်။ ဒါသည် local approximation ဖြင့်
ပြထားသော 2D map ဖြစ်ပြီး Web Mercator texture ကို တိကျစွာ reproject လုပ်ထားခြင်း မဟုတ်ပါ။

## $\color{red}{\text{၃။ Catchy XML တွင် texture ထည့်ခြင်း}}$

ပြင်ရမည့်ဖိုင်မှာ
`src/mujoco_4-1-2_px4_1-17_sim/models/box_frame_catchy_drone.xml` ဖြစ်သည်။

### $\color{cyan}{\text{၃.၁။ Texture နှင့် material}}$

ရှိပြီးသား `<asset>` အတွင်း အောက်ပါ element နှစ်ခု ထပ်ထည့်ပါ။
မူလ frame၊ rotor၊ grid materials များကို ဆက်ထားပါ။

```xml
<texture name="yangon_map_tex" type="2d"
         file="../../../.rom_submodules/map2sim/open_street/yangon_sim_square.png"/>
<material name="yangon_map_mat" texture="yangon_map_tex"
          texrepeat="1 1" texuniform="false"
          reflectance="0" specular="0" shininess="0"/>
```

Texture path သည် XML ဖိုင်ရှိသည့် `models/` directory မှ relative ဖြစ်သည်။
`../../../` က repo root သို့ ပြန်ရောက်သည်။ Launcher က PX4 directory သို့ `cd` လုပ်သော်လည်း
ဒီ asset path ကို XML တည်နေရာမှပင် resolve လုပ်မည်။
PNG ရှိပြီးသားဖြစ်၍ texture builder ကို ထပ် run ရန်၊ OSM tiles ထပ် download လုပ်ရန် မလိုပါ။

`texrepeat="1 1"` နှင့် `texuniform="false"` သည် geometry တစ်ခုလုံးပေါ်တွင်
ပုံတစ်ပုံတည်း ဖြန့်ပြရန်ဖြစ်သည်။ မူလ floor material ၏ `texrepeat="10 10"` ကို
map အတွက် မသုံးပါနှင့်။

### $\color{cyan}{\text{၃.၂။ Ground အပေါ်တွင် map ပြခြင်း}}$

`<worldbody>` အတွင်း၊ ရှိပြီးသား `floor` geom အောက်နှင့် `capture_drone` body အပြင်ဘက်တွင်
အောက်ပါ geom ထည့်ပါ။

```xml
<geom name="yangon_map" type="box"
      pos="-1919.659775 -1923.808449 0.001"
      size="3093.200679 3093.483159 0.001"
      material="yangon_map_mat"
      contype="0" conaffinity="0"/>
```

MuJoCo box `size` သည် half-size ဖြစ်၍ map အပြည့်အရွယ်မှာ ခန့်မှန်း
`6186.40 × 6186.97 m` ဖြစ်သည်။ ဒီ box ၏ အပေါ်မျက်နှာပြင်သည် `z = 0.002 m` တွင် ရှိသည်။
Floor နှင့် မျက်နှာပြင်တူလျှင် ဖြစ်နိုင်သော အလင်းတုန်ခြင်း၊ ပုံထပ်ခြင်းကို ရှောင်ရန်
မြေပုံကို `2 mm` မြှင့်ပြထားခြင်းဖြစ်သည်။

မူလ `floor` plane သည် collision ground အဖြစ် ဆက်ရှိသည်။
Map geom ၏ `contype="0" conaffinity="0"` ကြောင့် drone နှင့် collision မဖြစ်ပါ။
မြေပုံကို worldbody ထဲ ထည့်ထားခြင်းကြောင့် drone mass နှင့် rotor parameters မပြောင်းပါ။
PNG ထဲက အဆောက်အဦ၊ လမ်း၊ ရေကန်တို့သည် ပုံသာဖြစ်ပြီး 3D obstacles မဖြစ်လာပါ။

### $\color{cyan}{\text{၃.၃။ Camera အရွယ်အစားနှင့် clipping}}$

Map က ကီလိုမီတာအရွယ်ဖြစ်သောကြောင့် model ၏ auto extent နှင့် default camera
အလွန်ကျယ်သွားနိုင်သည်။ `<mujoco>` ၏ တိုက်ရိုက် child အဖြစ် အောက်ပါ element ထည့်ပါ။

```xml
<statistic center="0 0 1.2" extent="2"/>
```

ရှိပြီးသား `<visual>` အတွင်း အောက်ပါ element ထပ်ထည့်ပါ။

```xml
<map znear="0.005" zfar="10000"/>
```

`statistic` သည် viewer ၏ default framing အတွက်ဖြစ်သည်။ Physics timestep နှင့်
drone dynamics ကို မပြောင်းပါ။ `znear`၊ `zfar` သည် extent နှင့် မြှောက်သုံးသဖြင့်
ဒီဥပမာတွင် near clipping `0.01 m`၊ far clipping `20000 m` ဖြစ်သည်။

လက်ရှိဖိုင်တွင် `<asset>`၊ `<worldbody>`၊ `<visual>` ရှိပြီးသားဖြစ်၍
section အသစ်များ ထပ်မဖွင့်ဘဲ သက်ဆိုင်ရာ section အတွင်း element များကို ထည့်ပါ။

## $\color{red}{\text{၄။ PX4 origin ကို map နှင့် ကိုက်စေခြင်း}}$

Repo root `.tmuxinator.yml` ရှိ `CatchyDrone` pane command ကို အောက်ပါအတိုင်း ပြင်ပါ။
`qgc` window နှင့် session name ကို မူလအတိုင်း ဆက်ထားပါ။

```yaml
  - CatchyDrone:
      panes:
        - >-
          export PYTHONPATH="" &&
          export PX4_HOME_LAT="16.852642" &&
          export PX4_HOME_LON="96.183950" &&
          export PX4_HOME_ALT="50" &&
          source src/mujoco_4-1-2_px4_1-17_sim/.venv/bin/activate &&
          bash src/mujoco_4-1-2_px4_1-17_sim/rom_px4_mujoco_adapter/run_px4_sitl.sh --viewer;
          deactivate
```

Launcher က ဒီ variables များကို PX4 process သို့ ပို့သလို MuJoCo bridge သို့လည်း
`--latitude`၊ `--longitude`၊ `--altitude` arguments အဖြစ် ပို့ပေးသည်။
ဒါကြောင့် MuJoCo `(0, 0, 0)` နှင့် QGC တွင် ပြသော simulated GPS origin ကိုက်မည်။
Variables များကို pane command ထဲ တိုက်ရိုက်သတ်မှတ်ခြင်းက ရှိပြီးသား tmux server ၏
environment အပေါ် မှီခိုစရာမလိုစေပါ။

လက်ရှိ launcher default origin သည် `(16.8661, 96.1951)` ဖြစ်၍ အထက်ပါ map placement
နှင့် မကိုက်ပါ။ XML offset နှင့် PX4 home ကို တစ်စုံတည်း ပြင်ရမည်။
`PX4_HOME_ALT=50` ဆိုသည်မှာ local ground ၏ simulated MSL altitude ဖြစ်သည်။
PNG မှ မြေမျက်နှာသွင်ပြင်အမြင့်ကို တိုင်းယူထားခြင်း မဟုတ်ပါ။

## $\color{red}{\text{၅။ Load စစ်ခြင်းနှင့် trial run ခြင်း}}$

အောက်ပါ commands များသည် simulation `.venv` ရှိပြီးသားဟု ယူထားသည်။
Dependencies setup အတွက် [adapter အသုံးပြုနည်း](01_how_to_run_adapter.md) ကို ကြည့်ပါ။
Repo တွင် `clear_outputs_directory` script မရှိပါ။ အောက်ပါ load check သည် output ဖိုင်မထုတ်ဘဲ၊
`test_trials` က timestamp ပါ log အသစ်များ ထုတ်သဖြင့် ယခင် output ဖျက်ရန် မလိုပါ။

### $\color{cyan}{\text{၅.၁။ GUI မဖွင့်ဘဲ XML နှင့် PNG load စစ်ခြင်း}}$

အခန်း ၃ အတိုင်း XML ပြင်ပြီးမှ အောက်ပါ command ကို run ပါ။ PX4 နှင့် QGC ကို မစပါ။

```bash
# CLI: check XML, texture and adapter
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
source src/mujoco_4-1-2_px4_1-17_sim/.venv/bin/activate
PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
from pathlib import Path
import sys
import mujoco

sim = Path("src/mujoco_4-1-2_px4_1-17_sim").resolve()
sys.path.insert(0, str(sim))
from rom_px4_mujoco_adapter.adapter_config import DroneAdapterConfig
from rom_px4_mujoco_adapter.drone_adapter import MuJoCoPX4Adapter

model = mujoco.MjModel.from_xml_path(str(sim / "models/box_frame_catchy_drone.xml"))
data = mujoco.MjData(model)
config = DroneAdapterConfig.from_json(sim / "configs/catchy.json")
adapter = MuJoCoPX4Adapter(model, data, config)
model.texture("yangon_map_tex")
model.material("yangon_map_mat")
map_geom = model.geom("yangon_map")
assert map_geom.contype == 0 and map_geom.conaffinity == 0
print("PASS: map texture, geometry and Catchy adapter loaded")
print("Map center:", map_geom.pos)
print("Map half-size:", map_geom.size)
print("Rotor count:", len(adapter.geometry))
PY
deactivate
```

`PASS`၊ map center/half-size နှင့် rotor count `4` ထွက်ရမည်။
ဒီစစ်ဆေးမှုက ဖိုင် load နှင့် adapter တည်ဆောက်နိုင်မှုကို စစ်ခြင်းဖြစ်သည်။
မြေပုံအရောင်၊ ဦးတည်ရာနှင့် QGC connection ကို viewer trial တွင် ဆက်စစ်ရမည်။

### $\color{cyan}{\text{၅.၂။ Viewer နှင့် QGC ပါသော trial}}$

`catchy_adapter` session ရှိပြီးသားဆို ယခင် run ကို အရင်ရပ်ပါ။
`test_trials` သည် session ရှိပြီးသားကို တွေ့လျှင် error ဖြင့် ရပ်သည်။

```bash
# Test / GUI: one 120-second connection trial
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
source src/mujoco_4-1-2_px4_1-17_sim/.venv/bin/activate
bash test_trials 1 120
deactivate
```

ဖိုင်နာမည်အမှန်မှာ `test_trials` ဖြစ်သည်။ Script က `.venv` ကိုလည်း အတွင်းမှ activate လုပ်ပေးသည်။
Default QGC executable နေရာ မတူပါက run မတိုင်မီ `QGC_EXECUTABLE` ကို absolute path ပေးပါ။

Viewer တွင် Catchy drone အောက်၌ map မြင်ရမည်။ Mouse ဖြင့် zoom out/pan လုပ်၍
မြေပုံပတ်ဝန်းကျင်ကို ကြည့်နိုင်သည်။ `2048 × 2048` PNG ကို ခန့်မှန်း `6.19 km` အကျယ် ဖြန့်ထား၍
resolution သည် `3 m/pixel` ဝန်းကျင်သာရှိသည်။ Drone နားကို အလွန် zoom in လုပ်လျှင်
မြေပုံစာသားနှင့် လမ်းများ မပြတ်သားခြင်းသည် PNG resolution ကြောင့် ဖြစ်နိုင်သည်။

Trial ပြီးလျှင် session၊ viewer နှင့် QGC ကို script က ပိတ်ပေးသည်။
Connection အားလုံးကောင်းလျှင် `All 1 trial(s) completed successfully.` ထွက်မည်။
Logs ကို command ခေါ်ခဲ့သော directory ရှိ `output_<timestamp>.txt` နှင့်
`output_<timestamp>_panes/trial_1/` အောက်တွင် ကြည့်ပါ။

`test_trials` PASS သည် PX4 heartbeat၊ attitude၊ parameter response၊ QGC heartbeat နှင့်
actuator stream ကို စစ်ခြင်းဖြစ်သည်။ Map မှန်ကန်စွာ render ဖြစ်ကြောင်း သီးသန့်မစစ်ပါ။
ဒီ test က အလိုအလျောက် arm၊ takeoff သို့မဟုတ် waypoint flight မလုပ်ပါ။

## $\color{red}{\text{၆။ မြေပုံတစ်ခုလုံးကို အစမှ ကြည့်လိုလျှင်}}$

အောက်ပါ camera ပြင်ဆင်ချက်သည် optional ဖြစ်သည်။
`rom_px4_mujoco_adapter/sitl_transport.py` ထဲတွင်
`with mj_viewer.launch_passive(model, data) as viewer:` အောက်၊ `next_render = 0.0`
မတိုင်မီ ထည့်ပါ။ အခြား loop code များကို ဆက်ထားပါ။

```python
viewer.cam.lookat[:] = [-1919.659775, -1923.808449, 0.0]
viewer.cam.distance = 9000.0
viewer.cam.elevation = -90.0
viewer.cam.azimuth = 90.0
```

ဒီ ENU top view တွင် North က အပေါ်၊ East က ညာဘက်ဖြစ်သည်။ လက်ရှိ PNG အတွက်
texture flip မထည့်ဘဲ ပုံမူလဦးတည်ရာအတိုင်း ပြနိုင်သည်။ Map တစ်ခုလုံးကို ကြည့်သောအခါ
တစ်မီတာဝန်းကျင် drone သည် အလွန်သေးသွားမည်။ Drone နားကို ပြန်ကြည့်လိုလျှင်
camera target ကို `[0.0, 0.0, 1.2]`၊ distance ကို `6.0`၊ elevation ကို `-30.0` ပြောင်းပါ။

`run_yangon_sim_with_wp.py` ကို `test_trials` နှင့် တွဲ run ရန် မလိုပါ။
အဲဒီ script ၏ `test_drone` body နှင့် `qpos` တိုက်ရိုက်ပြောင်းသော waypoint loop ကို
Catchy adapter ထဲသို့ ကူးရန်လည်း မလိုပါ။ Catchy ၏ ရွေ့လျားမှုသည် PX4 actuator controls
နှင့် MuJoCo physics မှတစ်ဆင့် ဆက်လက်လုပ်ဆောင်မည်။

## $\color{red}{\text{၇။ လမ်းညွှန်ကို စစ်ဆေးထားမှု}}$

လက်ရှိပြင်ဆင်ထားသော Catchy model ကို MuJoCo `4.1.0` ဖြင့် `/tmp` directory မှ
load လုပ်၍ PNG path နှင့် headless render ကို စစ်ဆေးထားသည်။ မြေပုံဦးတည်ရာနှင့်
ထောင့်လေးထောင့်၏ GPS coordinates များသည် YAML ထဲက origin နှင့် ကိုက်သည်။

မူလ model နှင့် နှိုင်းယှဉ်ရာတွင် drone mass၊ inertia၊ actuator gears၊ adapter ထုတ်ပေးသော
PX4 parameters နှင့် floor collision settings မပြောင်းပါ။ Physics `1000 steps`၊
simulation time `2 seconds` အတွင်း ground ပေါ်ကျဆင်းနားသည့် position၊ velocity နှင့်
contact count တို့လည်း မူလ model နှင့် ကိုက်သည်။ Unit နှင့် launcher regression tests
**၇၂ ခုလုံး PASS** ဖြစ်သည်။

XML string မှ model ပြန်တည်ဆောက်သော ရှိပြီးသား adapter tests များတွင် PNG file assets ကို
MuJoCo သို့ ပေးပို့အောင် ပြင်ထားသည်။ YAML နှင့် pane Bash command syntax ကိုလည်း စစ်ထားသည်။
Live `test_trials` ကို ဒီ map ပါသော model ဖြင့် မစမ်းရသေးပါ။
