# $\color{#00c853}{\text{Upward camera stream အသုံးပြုနည်း}}$

Catchy drone body ပေါ်ရှိ `upward` camera သည် body အပေါ်ဘက်ကို ကြည့်သည်။
Drone စောင်းလျှင် camera လည်း လိုက်စောင်းသည်။ World အပေါ်ဘက်ကို အမြဲကြည့်သည့် gimbal မဟုတ်ပါ။
Optical centre သည် body origin အပေါ် `0.285 m`၊ vertical FOV သည် `90°` ဖြစ်သည်။
လက်ရှိ top pod ကိုသုံးပြီး camera ထပ်ထည့်ခြင်းက physics mass ကို မပြောင်းပါ။

ပို့ဆောင်ပုံမှာ MuJoCo RGB → GStreamer H.264 encoder → RTP/UDP ဖြစ်သည်။
တစ်ကြိမ် encode လုပ်ပြီး QGC `5600` နှင့် Python receiver `5601` ဆီ တူညီသော packet များပို့သည်။
Python က camera stream ကို သီးခြား decode လုပ်သည်။ QGC window ထဲက screen capture မဟုတ်ပါ။
QGC အတွင်း decoded frame ကို တိုက်ရိုက်ရယူလိုလျှင် QGC source ထဲ ထပ်မံချိတ်ဆက်ရမည်။

## $\color{red}{\text{၁။ Dependencies}}$

Simulation အတွက် လက်ရှိ `.venv` ကို သုံးသည်။ Video sender အတွက် Python dependency အသစ်မလိုပါ။
System တွင် `gst-launch-1.0`, `rawvideoparse`, `videoconvert`, `x264enc`, `h264parse`,
`rtph264pay`, `multiudpsink` plugins လိုသည်။ Receiver က PyGObject, GstVideo, NumPy,
OpenCV ကို သုံးသည်။ OpenCV ကို GStreamer backend ပါအောင် ပြန် build လုပ်ရန် မလိုပါ။

Ubuntu တွင် dependencies မရှိသေးလျှင် အောက်ပါအတိုင်း install လုပ်ပါ။

```bash
cd ~/Desktop/Git/catchy_aerial_interception
sudo apt-get install gstreamer1.0-tools gstreamer1.0-plugins-base \
  gstreamer1.0-plugins-good gstreamer1.0-plugins-bad \
  gstreamer1.0-plugins-ugly gstreamer1.0-libav \
  python3-gi python3-numpy python3-opencv python3-venv \
  gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0
/usr/bin/python3 -m venv --system-site-packages /tmp/catchy-video-venv
```

`clear_outputs_directory` script သည် repo တွင် မရှိပါ။ Frame output အတွက် `mktemp`
directory အသစ်သုံးသည်။

## $\color{red}{\text{၂။ Simulation နှင့် video sender}}$

လက်ရှိ SITL instance ကို ပိတ်ပြီး launcher တစ်ခုသာ run ပါ။
Default သည် `640×480`, `30 FPS`, H.264 `2000 kbit/s` ဖြစ်သည်။
Launcher က `--video` အတွက် `MUJOCO_GL=egl` ကို default ပေးသဖြင့် EGL driver လိုသည်။
Camera rendering/encoding ကို worker thread မှာ လုပ်ပြီး physics thread က snapshot တစ်ခုသာ
queue ထဲပေးသည်။ Receiver နှေးလျှင် frame အဟောင်းများကို စုမထားပါ။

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
MUJOCO_GL=egl bash src/mujoco_4-1-2_px4_1-17_sim/rom_px4_mujoco_adapter/run_px4_sitl.sh \
  --video --seconds 60
deactivate
```

`--video-host`, `--video-port`, `--video-frame-port`, `--video-width`,
`--video-height`, `--video-fps` ဖြင့် ပြောင်းနိုင်သည်။
Width ကို `4` နှင့်စားပြတ်ပြီး height ကို `2` နှင့်စားပြတ်ရမည်။
Model offscreen framebuffer `1280×720` ထက် မကျော်ရပါ။
အခြား model သုံးလျှင် `upward` ဟု အမည်ပေးထားသော camera လိုသည်။
`--video` သည် ပုံမှန် bridge/viewer mode အတွက်ဖြစ်ပြီး `--hover-test` mode တွင် မပါပါ။

## $\color{red}{\text{၃။ QGroundControl settings}}$

QGC version အလိုက် Application Settings → Video သို့မဟုတ် General → Video ထဲဝင်ပါ။

| Setting | Value |
|---|---|
| Video Source | UDP h.264 Video Stream |
| UDP Port / UDP URL | `5600` / `0.0.0.0:5600` |
| Video backend ရွေးနိုင်လျှင် | GStreamer |
| Disabled When Disarmed ရှိလျှင် | ပိတ်ထားပါ၊ disarmed အချိန်လည်းကြည့်ရန် |

Repo ရှိ QGC Daily `v5.1.5` AppImage တွင် `Video backend` ရွေးချယ်မှု မပါပါ။
ဒီ build အတွက် GStreamer ကိုပဲသုံးပြီး `Force CPU video path` ကို ON၊
`Force video decoder priority` ကို Software ထားနိုင်သည်။
အရင် sender ၏ x264 automatic sliced threading ဖြင့် အစိမ်းရောင်အတန်းများ
ဖြစ်ခြင်းကို သီးခြား QGC window တွင် ပြန်ဖော်ထုတ်နိုင်ခဲ့သည်။ Sender တွင်
`threads=1`, `sliced-threads=false`, `aud=true` သုံးထားပြီး ထိုပြဿနာကို ရှောင်ထားသည်။
Encoder ပြောင်းပြီးနောက် simulation/sender ကို restart လုပ်ရမည်။

Fly View တွင် video ကို ကြည့်နိုင်သည်။ MAVLink telemetry port နှင့် video port သီးခြားဖြစ်သည်။
QGC နှင့် Python receiver ကို UDP port တစ်ခုတည်း listen မလုပ်ပါနှင့်။
QGC setting ထဲတွင် arbitrary GStreamer command ထည့်ရန်မလိုပါ။

## $\color{red}{\text{၄။ Python နှင့် OpenCV frame capture}}$

အခြား terminal တစ်ခုတွင် run ပါ။ Sender ကို frame timeout `10 s` မကျော်မီ စတင်ထားပါ။

```bash
# CLI: receive 100 frames and save PNGs
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
source /tmp/catchy-video-venv/bin/activate
FRAME_OUTPUT_DIR="$(mktemp -d /tmp/catchy-upward-frames-XXXXXX)"
python src/mujoco_4-1-2_px4_1-17_sim/tools/capture_upward_frames.py \
  --port 5601 --frames 100 --output-dir "$FRAME_OUTPUT_DIR"
deactivate
```

```bash
# GUI: preview received frames without saving
cd ~/Desktop/Git/catchy_aerial_interception
export PYTHONPATH=""
source /tmp/catchy-video-venv/bin/activate
python src/mujoco_4-1-2_px4_1-17_sim/tools/capture_upward_frames.py \
  --port 5601 --frames 100000 --show
deactivate
```

`receive_frames()` သည် `(frame, pts_ns)` ပေးသည်။ `frame` သည် owned NumPy BGR array
ဖြစ်ပြီး shape သည် `(height, width, 3)` ဖြစ်သည်။ Detection/tracking ကို receiver loop ထဲ
ထည့်နိုင်သည်။ PTS သည် receiver pipeline time ဖြစ်ပြီး MuJoCo capture timestamp သို့မဟုတ်
MAVLink နှင့် synchronized timestamp မဟုတ်ပါ။

Receiver pipeline သည် `udpsrc → rtpjitterbuffer → rtph264depay → h264parse → avdec_h264
→ videoconvert → BGR → appsink` ဖြစ်သည်။ Buffer အများဆုံး frame တစ်ခုသာ ထားသည်။

## $\color{red}{\text{၅။ စစ်ဆေးထားမှုနှင့် ကန့်သတ်ချက်}}$

2026-12-14 တွင် EGL rendering ဖြင့် ရွေ့လျားနေသော overhead test object ကို H.264 encode
လုပ်ကာ localhost receiver နှစ်ခုဆီပို့ပြီး တစ်ခုလျှင် `320×240` BGR frame `30` စီ
decode/save လုပ်နိုင်ကြောင်း စမ်းသပ်ထားသည်။ Camera direction သည် body-up ဖြစ်ပြီး drone
လှည့်ရာနောက် လိုက်ကြောင်း unit test ပါသည်။ QGC Daily `v5.1.5` ကို သီးခြား virtual
display တွင် run ကာ မူလ encoder ၏ အစိမ်းရောင်အတန်းပြဿနာနှင့် ပြင်ပြီး encoder ၏
ကောင်းမွန်သော video ပြသမှုကို နှိုင်းယှဉ်စမ်းသပ်ထားသည်။

ဒီ implementation သည် RTP/H.264 ဖြစ်သည်။ H.265 နှင့် RTSP sender/server ကို မထည့်ထားပါ။
QGC က ထို source types များကိုလည်း ပံ့ပိုးသော်လည်း encoder/pipeline သီးခြားလိုသည်။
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
upward view တွင် တိမ်နည်းလာနိုင်သည်။
အစိမ်းရောင် frame/အတန်းများသည် skybox မရှိခြင်းကြောင့် မဟုတ်ပါ။
QGC display path ကို သီးခြားစစ်ရမည်။
Default scene ထဲတွင် test target ကို အမြဲတမ်းမထည့်ထားပါ။

ရင်းမြစ်များ: [QGC video settings](https://docs.qgroundcontrol.com/master/en/qgc-user-guide/settings_view/video.html),
[QGC GStreamer examples](https://github.com/mavlink/qgroundcontrol/blob/master/src/VideoManager/GStreamer/README.md),
[GStreamer appsink](https://gstreamer.freedesktop.org/documentation/app/appsink.html),
[multiudpsink](https://gstreamer.freedesktop.org/documentation/udp/multiudpsink.html)။
