# $\color{#00c853}{\text{QGC startup နှင့် Position mode စစ်ဆေးချက်}}$

2026-12-14 တွင် `pr-map` (`f92ce43`)၊ `main` (`7d6b1ce`) နှင့်
`to-pr-map` (`17c062a`) တို့ကို နှိုင်းယှဉ်စစ်ဆေးထားသည်။

## $\color{red}{\text{၁။ ယခုတွေ့ရှိသော အကြောင်းရင်း}}$

`./test_trials` သည် default `120 s`၊ `./test_trials 1 1000` သည် `1000 s`
စောင့်ကြည့်သည်။ QGC/PX4 စတင်ပုံ တူညီသည်။ နောက်ဆုံး မအောင်သော
`output_20261214_074910_panes/` တွင် startup အတွင်းကတည်းက QGC manual input
မရောက်ဘဲ `90 s` startup deadline တွင် check ကျသည်။ `1000 s` ပြည့်၍ ဖြစ်ခြင်းမဟုတ်ပါ။

Bundled QGC Daily တွင် metadata HTTP request ကြန့်ကြာစဉ် PX4 startup
`PARAM_VALUE` များ ရောက်လာလျှင် parameter loading က metadata အဆင့်မပြီးမီ
စတင်ပြီးဆုံးနိုင်သည်။ နောက်မှ InitialConnectStateMachine က parameter-ready
signal ကို စောင့်သည့်အခါ အစောပိုင်းက signal ထွက်ပြီးသားဖြစ်နေ၍
`initialConnectComplete` မရောက်တော့ပါ။ Virtual Joystick controls ပေါ်နေသော်လည်း
manual input မပို့သေးသဖြင့် PX4 က Position mode ကို `No manual control input`
ဖြင့် ငြင်းသည်။ GCS heartbeat ရောက်နေခြင်းက joystick အလုပ်လုပ်ကြောင်း မဆိုလိုပါ။

QGC debug logging နှင့် metadata response ကို `30 s` ကြန့်ကြာစေသော local proxy
သုံးပြီး ပြန်ဖော်ထုတ်ထားသည်။ အောက်ပါအချိန်များသည် QGC စတင်ပြီးနောက် wall seconds ဖြစ်သည်။

| စမ်းသပ်မှု | Parameter load complete | Parameter request state | Initial connection complete | QGC manual input |
|---|---:|---:|---:|---|
| QGC နှင့် PX4 တစ်ပြိုင်နက်စ | 8.395 | 33.813 | မရောက် | မရှိ |
| Checker parameter probe နောက်ရွှေ့ရုံ | 8.067 | 33.696 | မရောက် | မရှိ |
| PX4 startup ငြိမ်ပြီးမှ QGC စ | 33.831 | 33.802 | 33.866 | valid |

Checker probe ကို နောက်ရွှေ့ရုံဖြင့် မလုံလောက်ပါ။ PX4 ကိုယ်တိုင်လည်း startup
parameter updates ပို့သောကြောင့် QGC စတင်ချိန်ကိုပါ ပြောင်းထားသည်။
[Startup comparison evidence](../src/mujoco_4-1-2_px4_1-17_sim/validation/2026-12-14/qgc-startup-ordering.json)
တွင် logs နှင့် manual-input transitions ကို ကြည့်နိုင်သည်။

သက်ဆိုင်သော upstream code များမှာ
[VirtualJoystick.qml](https://github.com/mavlink/qgroundcontrol/blob/master/src/FlyView/VirtualJoystick.qml)၊
[ParameterManager.cc](https://github.com/mavlink/qgroundcontrol/blob/master/src/FactSystem/ParameterManager.cc)
နှင့် [InitialConnectStateMachine.cc](https://github.com/mavlink/qgroundcontrol/blob/master/src/Vehicle/InitialConnectStateMachine.cc)
ဖြစ်သည်။ User session တွင် HTTP request `33 s` ခန့်ကြန့်ကြာခြင်းနှင့် manual input
လုံးဝမစခြင်းကို တွေ့ထားပြီး၊ အတွင်းပိုင်း state အစဉ်ကို controlled reproduction မှ
အတည်ပြုထားခြင်းဖြစ်သည်။

## $\color{red}{\text{၂။ ပြင်ဆင်ချက်}}$

- tmux QGC pane သည် `.rom_scripts/run_qgc` ကို သုံးသည်။ Helper က payload
  UDP `14030` မှ PX4 heartbeat၊ simulation boot time အနည်းဆုံး `8 s` နှင့်
  parameter updates မရောက်သည်မှာ အနည်းဆုံး `2 s` ကို စစ်ပြီးမှ QGC ဖွင့်သည်။
  QGC UDP `14550` နှင့် checker UDP `14540` ကို မယူပါ။ Startup မရလျှင် `60 s`
  တွင် ရှင်းလင်းသော error ဖြင့် ရပ်သည်။
- Manual input စစ်သော checker သည် QGC input စတင်ပြီးမှ `MAV_SYS_ID` probe ပို့သည်။
  `test_trials` က နောက်ဆုံး `0.5 s` အတွင်း QGC `MANUAL_CONTROL` ရောက်မှ `READY`
  ပြပြီး၊ နောက်ပိုင်း ပြတ်လျှင် trial ကို fail လုပ်သည်။ Startup deadline သည် `90 s` ဖြစ်သည်။
- QGC အတွက် `QSG_NO_VSYNC=1` နှင့် Linux viewer အတွက် X display ရှိလျှင်
  `PYGLFW_LIBRARY_VARIANT=x11` ကို default ထားသည်။ Explicit overrides ကို ထိန်းထားသည်။
  ဤ background rendering ပြင်ဆင်ချက်များသာဖြင့် startup race မပြေလည်ခဲ့ပါ။

ဤပြင်ဆင်ချက်သည် bundled QGC startup race ကို launcher မှ ရှောင်ပေးခြင်းဖြစ်ပြီး
QGC binary ကို ပြင်ထားခြင်းမဟုတ်ပါ။ PX4 failsafe parameters နှင့် drone physics
ကို မပြောင်းထားပါ။

## $\color{red}{\text{၃။ ပြန်အသုံးပြုနည်း}}$

အဟောင်း session ပိတ်ပြီးမှ ပြန်စပါ။ `READY: QGC manual input is arriving`
ပြပြီးမှ arm/takeoff လုပ်ပါ။ Startup စောင့်နေစဉ် QGC window ချက်ချင်းမပေါ်သေးနိုင်ပါ။

```bash
# GUI: trial တစ်ကြိမ်၊ 1000 စက္ကန့်အထိ
cd ~/Desktop/Git/catchy_aerial_interception
./test_trials 1 1000
```

PX4 စပြီးသားရှိချိန် QGC ကို သီးခြားဖွင့်ရန်လည်း launcher အသစ်ကို သုံးနိုင်သည်။

```bash
# GUI
cd ~/Desktop/Git/catchy_aerial_interception
bash .rom_scripts/run_qgc
```

Manual input ကို terminal မှ စစ်လိုလျှင်:

```bash
# CLI
cd ~/Desktop/Git/catchy_aerial_interception
PX4_BIN="${PX4_DIRECTORY:-$HOME/Desktop/PX4-Autopilot}/build/px4_sitl_default/bin"
"$PX4_BIN/px4-listener" manual_control_setpoint -n 1
"$PX4_BIN/px4-listener" failsafe_flags -n 1
```

`manual_control_setpoint.valid: True` ဖြစ်ရမည်။ PX4 build အချို့တွင် listener
output သည် PX4 run နေသော CatchyDrone pane ထဲတွင် ပေါ်သည်။
`REQUIRE_MANUAL_INPUT=0` သည် autonomous connection-only စမ်းသပ်မှုအတွက်ဖြစ်ပြီး
interactive Position flight readiness ကို မစစ်ပါ။

## $\color{red}{\text{၄။ စမ်းသပ်ရလဒ်နှင့် ကန့်သတ်ချက်}}$

မူလ tmux config နှင့် `test_trials 1 1000` ကို အသုံးပြုသော နောက်ဆုံးစမ်းသပ်မှုတွင်
startup settled `8.04 s` simulation time မှ QGC ဖွင့်ပြီး metadata ကြန့်ကြာသော်လည်း
`76.52 s` wall time တွင် READY ရသည်။ QGC/MuJoCo နှစ်ခုလုံး minimize လုပ်ပြီး
အခြား Linux app active `63.95 s` အတွင်း takeoff `2.498 m`၊ Hold → Position → Hold၊
land/disarm အောင်သည်။ QGC manual input စပြီးနောက် ထပ်မပြတ်၊ failsafe မရှိပါ။
Landing ပြီးနောက် စမ်းသပ်မှုကို ရပ်ထားသဖြင့် `1000 s` အပြည့် connection check
ပြီးဆုံးကြောင်း မဆိုပါ။ Test harness ၏ shutdown wait timeout ကို owned processes
ပိတ်ပြီး ဖြေရှင်းထားကာ flight ရလဒ်ကို PX4 ULog မှ သီးခြားအတည်ပြုထားသည်။
[နောက်ဆုံး flight evidence](../src/mujoco_4-1-2_px4_1-17_sim/validation/2026-12-14/qgc-staged-1000-flight.json)
နှင့် [connection log](../src/mujoco_4-1-2_px4_1-17_sim/validation/2026-12-14/qgc-staged-1000-connection-trial.txt)
တွင် အသေးစိတ်ရှိသည်။

Unit tests `81` ခုလုံး PASS ဖြစ်သည်။ Controlled slow-metadata reproduction တွင်
staged startup ဖြင့် `initialConnectComplete` ရောက်ပြီး QGC manual input valid
ဖြစ်လာသည်။ Synthetic stick input သို့မဟုတ် GCS heartbeat ကို မပို့ထားပါ။

ယခင် QGC/MuJoCo နှစ်ခုလုံး minimize လုပ်သော စမ်းသပ်မှုတွင် အခြား Linux app
active `69.92 s` အတွင်း takeoff `2.499 m`၊ Hold → Position → Hold၊ land/disarm
အောင်ပြီး manual input မပြတ်၊ poll timeout မရှိခဲ့ပါ။ ထိုစမ်းသပ်မှုသည် startup
race ကို တမင်မဖန်တီးထားသဖြင့် startup ပြင်ဆင်ချက်အတွက် တစ်ခုတည်းသော သက်သေမဟုတ်ပါ။
[Minimized flight evidence](../src/mujoco_4-1-2_px4_1-17_sim/validation/2026-12-14/qgc-minimized-x11.json)
တွင် အသေးစိတ်ရှိသည်။

မူလ branch comparison တွင် `main` နှင့် `pr-map` headless/viewer သုံးခုစလုံး
synthetic manual input ရှိလျှင် Position mode၊ North `5 m` / East `3 m`
waypoint နှင့် landing အောင်ခဲ့သည်။ `to-pr-map` ကို source သာ နှိုင်းယှဉ်ထားသည်။
Model၊ adapter၊ active transport တူညီပြီး branch map ပြောင်းလဲမှုကြောင့်
Position prerequisite ပြောင်းထားခြင်း မတွေ့ပါ။

သီးခြား hover accuracy check တစ်ခုတွင် horizontal error `0.271 m` သည်
limit `0.25 m` ကျော်၍ FAIL ဖြစ်ထားသည်။ ယခင် simulator poll timeout အားလုံး၏
အကြောင်းရင်းကို ဤ QGC startup race တစ်ခုတည်းဖြင့် မသတ်မှတ်ထားပါ။
[Validation summary](../src/mujoco_4-1-2_px4_1-17_sim/validation/2026-12-14/summary.json)
တွင် စမ်းသပ်မှုတစ်ခုချင်းနှင့် ကန့်သတ်ချက်များကို သိမ်းထားသည်။
