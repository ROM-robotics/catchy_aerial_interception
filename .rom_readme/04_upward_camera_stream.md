# $\color{#00c853}{\text{Upward camera stream အသုံးပြုနည်း}}$

Catchy drone body ပေါ်ရှိ `upward` camera သည် body အပေါ်ဘက်ကို ကြည့်သည်။
Drone စောင်းလျှင် camera လည်း လိုက်စောင်းသည်။ World အပေါ်ဘက်ကို အမြဲကြည့်သည့် gimbal မဟုတ်ပါ။
Optical centre သည် body origin အပေါ် `0.285 m`၊ vertical FOV သည် `90°` ဖြစ်သည်။
လက်ရှိ top pod ကိုသုံးပြီး camera ထပ်ထည့်ခြင်းက physics mass ကို မပြောင်းပါ။

ပို့ဆောင်ပုံမှာ **MuJoCo RGB → GStreamer `videoconvert` → `YUY2` raw frame → `v4l2sink` → `/dev/video9`** ဖြစ်သည်။
`v4l2loopback` က virtual V4L2 capture device ဖန်တီးပေးပြီး QGC က ဒါကို **USB camera** အဖြစ် မြင်သည်။
H.264/RTP/UDP `5600` နှင့် Python/OpenCV receiver `5601` တို့ မရှိတော့ပါ။
QGC အတွင်း decoded frame ကို နောင်မှ detector ချိတ်လိုလျှင် Q8/Q10 အတိုင်း `QVideoSink` ကိုသုံးပါ။

## $\color{red}{\text{၁။ Dependencies}}$

Simulation အတွက် လက်ရှိ `.venv` ကို သုံးသည်။ Video sender အတွက် Python dependency အသစ်မလိုပါ။
System တွင် `gst-launch-1.0`, `rawvideoparse`, `videoconvert`, `v4l2sink`, `v4l2-ctl` နှင့်
kernel module `v4l2loopback` လိုသည်။ `x264enc`, `h264parse`, `rtph264pay`, `multiudpsink`,
libav, PyGObject, OpenCV receiver မလိုတော့ပါ။

Ubuntu တွင် dependencies မရှိသေးလျှင် အောက်ပါအတိုင်း install လုပ်ပါ။

```bash
cd ~/Desktop/Git/catchy_aerial_interception
sudo apt-get install gstreamer1.0-tools gstreamer1.0-plugins-base \
  gstreamer1.0-plugins-good v4l-utils
```

## $\color{red}{\text{၂။ v4l2loopback device ဖန်တီးခြင်း}}$

Simulation မစမီ တစ်ကြိမ် module ကို load လုပ်ပါ။ `exclusive_caps=1` က QGC က
format တစ်ခုတည်းကိုပဲ ညှိနှိုင်းစေပြီး အစိမ်း/မည်း frame ပြဿနာကို ရှောင်ပေးသည်။

```bash
cd ~/Desktop/Git/catchy_aerial_interception
sudo modprobe v4l2loopback video_nr=9 card_label="MuJoCo Fake Cam" exclusive_caps=1
v4l2-ctl --list-devices
v4l2-ctl -d /dev/video9 --list-formats-ext
```

`MuJoCo Fake Cam` နှင့် `/dev/video9` ပေါ်လာလျှင် အဆင်ပြေပြီ။ Module ကို ပြန်ဖယ်လိုလျှင်
`sudo modprobe -r v4l2loopback` သုံးပါ။ Secure Boot ဖွင့်ထားပြီး module ကို ငြင်းလျှင်
sign/MOK လုပ်ရမည်။

## $\color{red}{\text{၃။ Simulation နှင့် video sender}}$

လက်ရှိ SITL instance ကို ပိတ်ပြီး launcher တစ်ခုသာ run ပါ။
Default သည် `640×480`, `30 FPS`, raw `YUY2` ဖြစ်သည်။
Launcher က `--video` အတွက် `MUJOCO_GL=egl` ကို default ပေးသဖြင့် EGL driver လိုသည်။
Camera rendering နှင့် GStreamer stdin write ကို worker thread မှာ လုပ်ပြီး physics thread က
snapshot တစ်ခုသာ queue ထဲပေးသည်။ Worker နှေးလျှင် frame အဟောင်းကို ဖယ်ပြီး အသစ်သာ ဆက်ထားသည်။

```bash
# GUI: flight viewer + upward video sender
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
source src/mujoco_4-1-2_px4_1-17_sim/.venv/bin/activate
bash src/mujoco_4-1-2_px4_1-17_sim/rom_px4_mujoco_adapter/run_px4_sitl.sh \
  --viewer --video
deactivate
```

Viewer မဖွင့်ဘဲ offscreen video ပို့ရန် EGL backend ကို သုံးနိုင်သည်။ EGL driver လိုသည်။
GUI viewer နှင့် headless command ကို တစ်ပြိုင်နက် မ run ပါနှင့်။

```bash
# CLI: offscreen rendering for 60 simulation seconds
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
source src/mujoco_4-1-2_px4_1-17_sim/.venv/bin/activate
MUJOCO_GL=egl bash src/mujoco_4-1-2_px4_1-17_sim/rom_px4_sitl.sh \
  --video --seconds 60
deactivate
```

`--video-device` ဖြင့် `/dev/video9` အစား အခြား loopback device ပြောင်းနိုင်သည်။
`--video-width`, `--video-height`, `--video-fps` ဖြင့်လည်း ပြောင်းနိုင်သည်။
Width ကို `4` နှင့်စားပြတ်ပြီး height ကို `2` နှင့်စားပြတ်ရမည်။
Model offscreen framebuffer `1280×720` ထက် မကျော်ရပါ။
အခြား model သုံးလျှင် `upward` ဟု အမည်ပေးထားသော camera လိုသည်။
`--video` သည် ပုံမှန် bridge/viewer mode အတွက်ဖြစ်ပြီး `--hover-test` mode တွင် မပါပါ။

## $\color{red}{\text{၄။ QGroundControl settings}}$

QGC version အလိုက် Application Settings → Video သို့မဟုတ် General → Video ထဲဝင်ပါ။

| Setting | Value |
|---|---|
| Video Source | `MuJoCo Fake Cam` (attached USB camera) |
| USB Camera Format | `YUYV` / `YUY2` (sender နဲ့ တူရမယ်) |
| Disabled When Disarmed ရှိလျှင် | ပိတ်ထားပါ၊ disarmed အချိန်လည်းကြည့်ရန် |

UDP port၊ RTSP URL နှင့် arbitrary GStreamer command ထည့်စရာ မလိုပါ။
Fly View တွင် virtual camera ကို ကြည့်နိုင်သည်။ MAVLink telemetry နှင့် video device သီးခြားဖြစ်သည်။
Android QGC က ဒီ Linux virtual device ကို မမြင်ပါ — **Linux host ပဲ** အဆင်ပြေသည်။

## $\color{red}{\text{၅။ Python/OpenCV receiver မရှိတော့ပါ}}$

UDP `5601` နှင့် `tools/capture_upward_frames.py` ကို ဖယ်ရှားထားသည်။
`/dev/video9` ကိုလည်း **တစ် process ပဲ** ပိုင်နိုင်သည် — QGC က ဖွင့်ထားလျှင် အခြား process က
ပြန်ဖွင့်လို့ မရပါ။ နောင်တွင် detection/tracking အတွက် decoded frame လိုအပ်လျှင်
QGC ကို တိုက်ရိုက် develop လုပ်ပြီး `QVideoSink` ကနေ frame ယူပါ (Q8/Q10)။
Sender ဘက်မှာ ဒုတိယ receiver port ပြန်ထည့်စရာ မလိုပါ။

## $\color{red}{\text{၆။ စစ်ဆေးထားမှုနှင့် ကန့်သတ်ချက်}}$

2026-12-14 တွင် `unit test 93/93` အောင်မြင်ပြီး `--video` CLI က
`--video-device`, `--video-width`, `--video-height`, `--video-fps` ကို လက်ခံကြောင်း စစ်ထားသည်။
ဒီ implementation မှာ x264 မပါလို့ အရင် sliced-threading အစိမ်းရောင်အတန်းပြဿနာ
သက်ဆိုင်တော့ပါ။ Camera direction သည် body-up ဖြစ်ပြီး drone လှည့်ရာနောက် လိုက်ကြောင်း
unit test ပါသည်။

Upward camera မြင်ကွင်းထဲတွင် object မရှိလျှင် background သာ မြင်ရမည်။
`day_sky` procedural gradient skybox ထည့်ထားသဖြင့် အမည်းနောက်ခံအစား အပြာရောင်
ကောင်းကင်မြင်ရမည်။ XML ပြောင်းပြီးလျှင် simulation ကို restart လုပ်ရမည်။
`models/cloud_layer.xml` တွင် အမြင့် `85–110 m` ရှိ stationary cloud အစု `49` စု
ထည့်ထားသည်။ World origin ပတ်လည် ခန့်မှန်း `±320 m` အထိ ဖြန့်ထားပြီး drone
ရွေ့လျှင် frame ထဲက တိမ်တည်နေရာ ပြောင်းသည်။ Drone လှည့်/စောင်းလျှင်လည်း မြင်ကွင်းပြောင်းသည်။
တိမ်များက world ထဲတွင် ရပ်နေပြီး wind animation မပါပါ။ ရွေ့လျားမှုမြင်သာစေရန်
အသုံးပြုသော ရိုးရှင်းသည့် visual geometry ဖြစ်ပြီး collision နှင့် drone mass မထည့်ပါ။
Drone ရပ်ပြီး attitude တည်ငြိမ်နေလျှင် frame တွေ ဆင်တူနေခြင်းသည် ပုံမှန်ဖြစ်သည်။
Cloud region အပြင်သို့ ထွက်လျှင် သို့မဟုတ် cloud layer အထက်သို့ တက်လျှင်
upward view တွင် တိမ်နည်းလာနိုင်သည်။ အစိမ်းရောင် frame/အတန်းများသည် skybox မရှိခြင်းကြောင့် မဟုတ်ပါ။
Default scene ထဲတွင် test target ကို အမြဲတမ်းမထည့်ထားပါ။

ရင်းမြစ်များ: [v4l2loopback](https://github.com/umlaeute/v4l2loopback),
[GStreamer v4l2sink](https://gstreamer.freedesktop.org/documentation/video4linux2/v4l2sink.html),
[QGC video settings](https://docs.qgroundcontrol.com/master/en/qgc-user-guide/settings_view/video.html)။
