# $\color{#00c853}{\text{CADDXFPV Ratel 2 camera parameters}}$

ဒီ file မှာ CADDXFPV Ratel 2 camera ရဲ့ specification, intrinsic value တွေနဲ့ detector / ROS 2 အတွက် သုံးနိုင်တဲ့ config တွေကို ဖော်ပြထားပါတယ်။

## $\color{red}{\text{Camera specifications}}$

- **Focal length:** 2.1 mm (FOV 165°)
- **Sensor:** 1/1.8 inch Starlight Sensor
- **Video signal type:** Analog (CVBS) — digital pixel width/height အသေမရှိပါဘူး။
- **Horizontal resolution:** 1200TVL
- **Aspect ratio:** 4:3 / 16:9 (OSD menu ကနေ ပြောင်းလို့ရပါတယ်)
- **TV system နဲ့ digital capture resolution:**
  - **PAL:** 720 × 576 pixels (Width × Height)
  - **NTSC:** 720 × 480 pixels (Width × Height)
- **Physical dimensions (W × H × D):** 19 mm × 19 mm × 20 mm
- **Weight:** 5.9 g

## $\color{red}{\text{Camera intrinsic parameters}}$

- **Lens focal length:** 2.1 mm
- **Sensor size:** 1/1.8 inch (4:3 active area ≈ 7.18 mm × 5.32 mm)

### $\color{cyan}{\text{Intrinsic summary 4:3 sensor mode}}$

| TV standard | Resolution (W × H) | fx (px) | fy (px) | cx (px) | cy (px) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **PAL** | 720 × 576 | **210.58** | **227.37** | **360.0** | **288.0** |
| **NTSC** | 720 × 480 | **210.58** | **189.47** | **360.0** | **240.0** |

### $\color{cyan}{\text{Camera intrinsic matrices}}$

Intrinsic matrix K က အောက်ပါအတိုင်းဖြစ်ပါတယ်။

#### $\color{orange}{\text{PAL 720 by 576}}$

```text
[ 210.58,    0.0, 360.0 ]
[    0.0, 227.37, 288.0 ]
[    0.0,    0.0,   1.0 ]
```

16:9 OSD mode ကို ပြောင်းသုံးရင် fx = 196.88, fy = 280.00 (PAL) နဲ့ fx = 196.88, fy = 233.33 (NTSC) ဖြစ်သွားပါတယ်။

## $\color{red}{\text{ROS 2 camera info YAML file PAL 720 by 576}}$

ဒီ YAML ကို `ratel2_pal.yaml` အဖြစ် သိမ်းပြီး `camera_info_manager` ဒါမှမဟုတ် `usb_cam` / `v4l2_camera` node တွေရဲ့ `camera_info_url` parameter မှာ တိုက်ရိုက်ထည့်သုံးနိုင်ပါတယ်။

```yaml
image_width: 720
image_height: 576
camera_name: caddxfpv_ratel2_pal
camera_matrix:
  rows: 3
  cols: 3
  data: [210.58,   0.00, 360.00,
           0.00, 227.37, 288.00,
           0.00,   0.00,   1.00]
distortion_model: plumb_bob
distortion_coefficients:
  rows: 1
  cols: 5
  data: [0.0, 0.0, 0.0, 0.0, 0.0]
rectification_matrix:
  rows: 3
  cols: 3
  data: [1.0, 0.0, 0.0,
         0.0, 1.0, 0.0,
         0.0, 0.0, 1.0]
projection_matrix:
  rows: 3
  cols: 4
  data: [210.58,   0.00, 360.00, 0.00,
           0.00, 227.37, 288.00, 0.00,
           0.00,   0.00,   1.00, 0.00]
```

မှတ်ချက်: လက်တွေ့ hardware မှာ 165° wide-angle lens ကြောင့် barrel distortion ရှိနိုင်တာမို့ `distortion_coefficients` နေရာမှာ `[0.0, ...]` အစား အောက်က command နဲ့ တကယ်တိုင်းထွက်လာတဲ့ k1, k2, p1, p2, k3 တန်ဖိုးတွေ ပြန်ဖြည့်ပေးဖို့ လိုအပ်ပါတယ်။

```bash
cd ~/Desktop/Git/catchy_aerial_interception
ros2 run camera_calibration cameracalibrator
```

## $\color{red}{\text{Detector အတွက် parameter config}}$

Detector config / header / code ထဲမှာ အောက်ပါတန်ဖိုးတွေကို တိုက်ရိုက်ထည့်သုံးနိုင်ပါတယ်။

### $\color{cyan}{\text{PAL mode 720 by 576}}$

- focal_length: 2.1 mm (သို့မဟုတ် pixel focal length သုံးရင် fx = 210.58, fy = 227.37, ပျမ်းမျှ 218.98 px)
- image_width: 720
- image_height: 576

### $\color{cyan}{\text{NTSC mode 720 by 480}}$

- focal_length: 2.1 mm (သို့မဟုတ် pixel focal length သုံးရင် fx = 210.58, fy = 189.47, ပျမ်းမျှ 200.03 px)
- image_width: 720
- image_height: 480

### $\color{cyan}{\text{Ready to use snippets PAL default}}$

YAML / config format:

```yaml
focal_length: 2.1       # in mm (or use 210.58 if in pixels)
image_width: 720
image_height: 576
```

## $\color{red}{\text{Q1. လက်ရှိ video device က PAL လား NTSC လား}}$

**အဖြေ: နှစ်ခုလုံး မဟုတ်ပါဘူး။** လက်ရှိ `/dev/video9` က analog CVBS signal မဟုတ်ဘဲ MuJoCo က render ထုတ်တဲ့ **digital V4L2 loopback camera** ဖြစ်ပါတယ်။

အထောက်အထား:

- `sitl_transport.py` ရဲ့ default တန်ဖိုးတွေက `--video-device /dev/video9`, `--video-width 640`, `--video-height 480`, `--video-fps 30` ဖြစ်ပါတယ်။
- `upward_video.py` ရဲ့ GStreamer pipeline က `rawvideoparse format=rgb` → `videoconvert` → `video/x-raw,format=YUY2,width=640,height=480,framerate=30/1` → `v4l2sink` ဖြစ်ပါတယ်။
- ဒါကြောင့် output က **640 × 480 progressive, 30 fps, YUY2** digital frame ဖြစ်ပြီး PAL (720 × 576, 25 fps) ရော NTSC (720 × 480, ~29.97 fps) ရော မဟုတ်ပါဘူး။
- အပေါ်က PAL/NTSC တန်ဖိုးတွေက **လက်တွေ့ CADDXFPV Ratel 2 ရဲ့ analog CVBS output** အတွက်သာ သက်ဆိုင်ပါတယ်။ QGC ကတော့ `/dev/video9` ကို USB camera အနေနဲ့ ဖတ်နေတာမို့ TV standard မပါဝင်ပါဘူး။

PAL နဲ့ တူအောင် လိုချင်ရင် `--video-width 720 --video-height 576 --video-fps 25` သုံးနိုင်ပါတယ်။ NTSC နဲ့ နီးစပ်ချင်ရင် `--video-width 720 --video-height 480 --video-fps 30` သုံးနိုင်ပါတယ်။ ဒါပေမယ့် ထွက်လာတာက **digital YUY2** ပဲ ဖြစ်နေဆဲပါ။

## $\color{red}{\text{Q2. လက်တွေ့ receiver ကနေ YUY2 ပဲ ရလား}}$

**အဖြေ: ဟုတ်ပါတယ် — host ဘက်မှာတော့ ပုံမှန်အားဖြင့် digital YUY2 ပဲ ရပါတယ်။** PAL/NTSC ဆိုတာ camera ရဲ့ analog CVBS signal standard ဖြစ်ပြီး pixel format မဟုတ်ပါဘူး။

လက်တွေ့ signal chain:

- `CADDXFPV Ratel 2` (analog CVBS, PAL သို့မဟုတ် NTSC) → `VTx` → `VRx` → analog CVBS out (RCA/BNC) → USB capture dongle သို့မဟုတ် receiver ရဲ့ built-in digitizer → V4L2 node (`YUY2` / `MJPEG` / `NV12`) → QGC
- `VRx` က analog CVBS ပဲ ထုတ်ရင် digitization က capture dongle မှာ ဖြစ်ပါတယ်။
- `VRx` မှာ HDMI/USB output ပါရင် digitization က receiver ထဲမှာပဲ ဖြစ်ပြီး host က digital stream ကို တိုက်ရိုက်ရပါတယ်။
- နှစ်ခုလုံးမှာ host က မြင်ရတာက **digital frame** ဖြစ်ပါတယ်။ `YUY2` က အသုံးအများဆုံးဖြစ်ပြီး PAL/NTSC ရဲ့ YUV 4:2:2 sampling နဲ့လည်း ကိုက်ညီပါတယ်။
- PAL ဆိုရင် digitized frame က `720 × 576 @ 25 fps`, NTSC ဆိုရင် `720 × 480 @ ~29.97 fps` ဖြစ်တာက PAL/NTSC ရဲ့ လက္ခဏာ ကျန်နေတာပါ (color encoding ကတော့ BT.601)။

ဒါကြောင့် simulation မှာလည်း `/dev/video9` ကနေ `YUY2` ပဲ ထုတ်တာက မှားမနေပါဘူး။ PAL နဲ့ တူချင်ရင် resolution/fps ကိုပဲ ညှိပါ:

- PAL-like: `--video-width 720 --video-height 576 --video-fps 25`
- NTSC-like: `--video-width 720 --video-height 480 --video-fps 30`

ဒီ flag တွေကို tmux config ထဲက `run_px4_sitl.sh` command မှာ ထည့်ပေးရင် QGC က PAL-like frame ကို ဖတ်ပါလိမ့်မယ်။ သဘောတူရင် ထည့်ပေးပါမယ်။
