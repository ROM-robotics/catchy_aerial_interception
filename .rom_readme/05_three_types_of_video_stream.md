# $\color{#00c853}{\text{Video Stream ပို့ဆောင်နည်း ၃ မျိုး}}$

## $\color{red}{\text{၁။ Video Stream ကို ဘယ်လိုပို့လဲ?}}$

### $\color{cyan}{\text{(က) Analog FPV စနစ်မှတစ်ဆင့် ပို့ခြင်း}}$

ပုံမှန် FPV Drone အများစုမှာ သုံးတဲ့ နည်းလမ်းဖြစ်ပါတယ်။

- ဒရုန်းဘက်ခြမ်း: FPV Camera → Flight Controller (OSD ထည့်ရန်) → 5.8 GHz Analog VTX မှတစ်ဆင့် ရေဒီယိုလှိုင်းဖြင့် ထုတ်လွှင့်ပါတယ်။
- မြေပြင်ဘက်ခြမ်း (Ground Station): Laptop သို့မဟုတ် Android ဖုန်းမှာ 5.8 GHz OTG USB Receiver (VRX) (ဥပမာ- Eachine ROTG01/ROTG02 သို့မဟုတ် Skydroid 5.8G Receiver) ကို တပ်ဆင်ရပါတယ်။
- ဒီ USB Receiver က Laptop/ဖုန်းမှာ UVC Webcam (USB Camera) အနေနဲ့ ပေါ်လာပြီး USB camera ကို ပံ့ပိုးတဲ့ QGC build/platform မှာ ရွေးချယ်ကြည့်ရှုနိုင်ပါတယ်။

### $\color{cyan}{\text{(ခ) Digital All-in-One Ground Station သုံးခြင်း}}$

PX4/ArduPilot ဒရုန်းတွေမှာ အသုံးများတဲ့ စနစ်ဖြစ်ပါတယ်။
ဥပမာ- Skydroid, SIYI, Herelink တို့ဖြစ်ပါတယ်။

- ဒရုန်းပေါ်က Air Unit ကနေ မြေပြင်က Ground Unit (ဥပမာ Skydroid H12/H16, SIYI MK15/HM30) ဆီ Digital လှိုင်းနဲ့ ပို့ပေးပါတယ်။
- Ground Unit က ထုတ်ပေးတဲ့ RTSP သို့မဟုတ် UDP (H.264/H.265) stream ကို QGC မှာ သက်ဆိုင်ရာ Video Source၊ RTSP URL သို့မဟုတ် UDP Port သတ်မှတ်ပြီး ကြည့်နိုင်ပါတယ်။

### $\color{cyan}{\text{(ဂ) Companion Computer မှတစ်ဆင့် ပို့ခြင်း}}$

AI / ROS 2 / Autonomous Drone တွေမှာ အသုံးများပါတယ်။
Companion Computer ဥပမာများမှာ Raspberry Pi / Jetson / Rockchip တို့ဖြစ်ပြီး
Wi-Fi / 4G / Radio Link မှတစ်ဆင့် ပို့နိုင်ပါတယ်။

- ဒရုန်းပေါ်က Companion Computer မှာ CSI/USB Camera တပ်ဆင်ပါတယ်။
- GStreamer ဖြင့် H.264 encode လုပ်ပြီး RTP/UDP နဲ့ ပို့ခြင်း၊ သို့မဟုတ် MediaMTX ကဲ့သို့ RTSP Server မှတစ်ဆင့် Ground Station က stream ရယူခြင်းတို့ကို သုံးနိုင်ပါတယ်။

## $\color{red}{\text{Q1. အခု လက်ရှိ video stream က ဘယ်နည်းလမ်းကို သုံးထားတာလဲ?}}$

**နည်းလမ်း (ဂ) ရဲ့ software video pipeline ကို သုံးထားပါတယ် — ဒါပေမယ့် network မဟုတ်ဘဲ virtual camera အဖြစ် ထုတ်ပေးတာပါ။**
လက်ရှိ MuJoCo simulation မှာတော့ Companion Computer နဲ့ CSI/USB Camera အစား
simulation run နေတဲ့ computer နဲ့ MuJoCo ရဲ့ `upward` camera ကို သုံးထားပါတယ်။
`v4l2loopback` က `/dev/video9` ဆိုတဲ့ virtual V4L2 capture device ဖန်တီးပေးပြီး
QGC က ဒါကို USB camera အဖြစ် ဖတ်တယ်။ Wi-Fi / 4G / Radio Link hardware ကို မသုံးထားပါဘူး။

ပို့ဆောင်ပုံက **MuJoCo upward camera → RGB frames → `videoconvert` → `YUY2` → `v4l2sink` → `/dev/video9`** ဖြစ်ပါတယ်။
H.264 encode၊ RTP packet နဲ့ UDP `5600` ကို ဖယ်ရှားထားပါတယ်။ Python/OpenCV receiver လည်း မရှိတော့ပါဘူး။

| လက်ခံသူ | Default device | လက်ခံပုံ |
| --- | --- | --- |
| QGroundControl (QGC) | `/dev/video9` | Video Source ထဲက `MuJoCo Fake Cam` USB camera ကို ရွေးပါတယ်။ |

လက်ရှိ stream ကို `--video` ဖြင့် ဖွင့်ရပြီး default video settings က `640×480`၊
`30 FPS`, raw `YUY2` ဖြစ်ပါတယ်။
ဒီ implementation မှာ Analog VTX၊ Digital Air Unit / Ground Unit နဲ့ RTSP server မပါပါ။

Implementation ကို [video sender](../src/mujoco_4-1-2_px4_1-17_sim/rom_px4_mujoco_adapter/upward_video.py)၊
[launcher options](../src/mujoco_4-1-2_px4_1-17_sim/rom_px4_mujoco_adapter/sitl_transport.py) မှာ စစ်ဆေးနိုင်ပါတယ်။
Run နည်းနဲ့ QGC settings အပြည့်အစုံကို [Upward camera stream အသုံးပြုနည်း](./04_upward_camera_stream.md) မှာ ကြည့်နိုင်ပါတယ်။

## $\color{red}{\text{Q2. ဘယ်နည်းလမ်းက အကွာအဝေး အဝေးဆုံးထိ ဖမ်းယူနိုင်သလဲ?}}$

ဒီမှာ အကွာအဝေးဆိုတာ ဒရုန်းနဲ့ Ground Station ကြား **video stream လက်ခံရရှိနိုင်တဲ့ အကွာအဝေး** ကို ဆိုလိုပါတယ်။
Camera က အဝေးက object ကို မြင်နိုင်တဲ့အကွာအဝေးနဲ့တော့ သီးခြားဖြစ်ပါတယ်။

**4G/5G network နဲ့ Internet ကို သုံးခွင့်ရှိရင် နည်းလမ်း (ဂ) က Ground Station ကို အဝေးဆုံးနေရာကနေ video ကြည့်နိုင်စေပါတယ်။**
ဒရုန်းဘက်မှာ cellular coverage နဲ့ လုံလောက်တဲ့ upload bandwidth ရှိပြီး Ground Station ဘက်မှာလည်း
Internet ချိတ်ဆက်နိုင်ရပါမယ်။ နှစ်ဖက်တိုက်ရိုက် radio link ရဲ့ အကွာအဝေးအစား
network coverage နဲ့ Internet ချိတ်ဆက်မှုက အဓိကကန့်သတ်ချက် ဖြစ်လာပါတယ်။
ဥပမာ [DroneEngage](https://cloud.ardupilot.org/de-what-is.html) က Companion Computer နဲ့
4G/LTE/5G မှတစ်ဆင့် video streaming ကို ပံ့ပိုးပါတယ်။

| နည်းလမ်း | အကွာအဝေးအတွက် စဉ်းစားရန် |
| --- | --- |
| (က) Analog FPV 5.8 GHz | VTX power၊ antenna၊ receiver sensitivity၊ အတားအဆီးနဲ့ interference ပေါ် မူတည်ပါတယ်။ နည်းလမ်းအမည်တစ်ခုတည်းနဲ့ အများဆုံး km မသတ်မှတ်နိုင်ပါ။ |
| (ခ) Digital Air Unit / Ground Unit | Model အလိုက် သတ်မှတ်ထားတဲ့ range ကို ကြည့်ရပါတယ်။ ဥပမာ SIYI HM30 ရဲ့ လက်ရှိ specification မှာ အတားအဆီးနဲ့ interference မရှိတဲ့အခြေအနေအတွက် အများဆုံး `20 km` ဖော်ပြထားပါတယ်။ |
| (ဂ) Companion Computer + Wi-Fi / Radio Link | သုံးထားတဲ့ Wi-Fi / Radio hardware ရဲ့ range ပေါ် မူတည်ပါတယ်။ Companion Computer ထည့်ရုံနဲ့ range မတိုးပါ။ |
| (ဂ) Companion Computer + 4G/5G + Internet | Network ချိတ်ဆက်မှုရှိရင် Ground Station က တခြားမြို့/နိုင်ငံမှာရှိလည်း stream ကြည့်နိုင်ပါတယ်။ ဒရုန်းဘက် cellular coverage၊ upload bandwidth၊ latency နဲ့ packet loss က အဓိကဖြစ်ပါတယ်။ |

HM30 ရဲ့ `20 km` ကိန်းဂဏန်းအတွက် [SIYI official specifications](https://www.siyi.biz/en/product/image-digital-link/hm30/spec/) ကို ကိုးကားထားပါတယ်။
ထုတ်လုပ်သူဖော်ပြတဲ့ အခြေအနေအောက်က အများဆုံးတန်ဖိုးဖြစ်ပြီး နေရာတိုင်းမှာ ရမယ်လို့ အာမခံထားတာ မဟုတ်ပါ။

**Internet မရှိဘဲ တိုက်ရိုက်ဖမ်းယူမယ်ဆိုရင် (က)၊ (ခ)၊ (ဂ) ထဲက ဘယ်နည်းလမ်းက အမြဲအဝေးဆုံးလဲလို့ မသတ်မှတ်နိုင်ပါ။**
Radio hardware၊ antenna၊ ပို့အား၊ line of sight၊ interference နဲ့ လိုအပ်တဲ့ video quality ကို နှိုင်းယှဉ်ရပါမယ်။
RTP/UDP သို့မဟုတ် RTSP ရွေးခြင်းတစ်ခုတည်းက radio range ကို မတိုးပေးပါ။

လက်ရှိ repo က localhost virtual camera stream ဖြစ်လို့ ပြင်ပ radio range ကို မစမ်းသပ်ထားပါ။
`--video-device` ပြောင်းရုံနဲ့ 4G Internet မှတစ်ဆင့် အလိုအလျောက် ကြည့်နိုင်မှာမဟုတ်ဘဲ
modem၊ network routing နဲ့ လိုအပ်သလို VPN/relay စီစဉ်ပေးရပါမယ်။

## $\color{red}{\text{Q3. အဲ့ဒီနည်းလမ်း ၃ မျိုးလုံးကို QGroundControl က support ပေးလား?}}$

**သုံးမျိုးလုံးက video ကို QGC မှာ ကြည့်နိုင်ပါတယ်။ QGC လက်ခံနိုင်တဲ့ USB camera သို့မဟုတ် network stream အဖြစ် ထုတ်ပေးရပါမယ်။**
QGC က လက်ခံပြသတဲ့ software ဖြစ်ပြီး 5.8 GHz analog signal နဲ့ digital radio signal ကို
လက်ခံဖို့ သက်ဆိုင်ရာ receiver hardware လိုပါတယ်။

| နည်းလမ်း | QGC ဆီ ဝင်လာရမယ့်ပုံစံ | QGC မှာ ရွေးရန်နဲ့ လိုအပ်ချက် |
| --- | --- | --- |
| (က) Analog FPV | Analog VRX + USB capture မှ UVC camera အဖြစ် ထုတ်ပေးခြင်း | USB camera ကို ပံ့ပိုးတဲ့ QGC build/platform မှာ Video Source ထဲက capture device အမည်ကို ရွေးပါ။ Receiver က analog output ပဲပေးရင် USB capture device ထပ်လိုပါတယ်။ |
| (ခ) Digital Air Unit / Ground Unit | Ground Unit မှ QGC လက်ခံနိုင်တဲ့ RTSP သို့မဟုတ် RTP/UDP stream ထုတ်ပေးခြင်း | `RTSP Video Stream`၊ `UDP h.264 Video Stream` သို့မဟုတ် `UDP h.265 Video Stream` ကို output နဲ့ကိုက်အောင် ရွေးပါ။ Brand/model တိုင်းက ဒီ output ပေးမယ်လို့ မယူဆရပါ။ |
| (ဂ) Companion Computer | GStreamer / RTSP server မှ QGC လက်ခံနိုင်တဲ့ encoded stream ပို့ပေးခြင်း | RTSP ဆို URL ထည့်ပါ။ RTP/H.264 over UDP ဆို `UDP h.264 Video Stream` ရွေးပြီး QGC ဘက်က listen လုပ်မယ့် port သတ်မှတ်ပါ။ |

အထက်ပါ source types နဲ့ USB camera ရွေးချယ်မှုကို [QGC official video settings](https://docs.qgroundcontrol.com/master/en/qgc-user-guide/settings_view/video.html) မှာ ဖော်ပြထားပါတယ်။
QGC version၊ build၊ OS နဲ့ decoder ရရှိနိုင်မှုအလိုက် options နဲ့ camera support ကွာနိုင်ပါတယ်။
အထူးသဖြင့် Android မှာ OTG receiver တပ်ရုံနဲ့ မလုံလောက်ပါ။ Official master documentation အရ
Android က external camera ကို app တွေဆီ ပေးသုံးနိုင်တဲ့ device ဖြစ်မှ USB camera ပေါ်လာပါတယ်။

4G/5G သုံးထားလည်း QGC ဆီ ရောက်လာတဲ့ stream format နဲ့ network routing ကို ကိုက်ညီအောင် စီစဉ်ရပါတယ်။
Cloud service တစ်ခုက browser ထဲမှာ video ပြနိုင်တာနဲ့ QGC မှာပါ အလိုအလျောက်ပြနိုင်မယ်လို့ မဆိုလိုပါ။
MAVLink telemetry ချိတ်ဆက်မိတာတစ်ခုတည်းကလည်း video ရောက်နေပြီလို့ မဆိုလိုပါ။

လက်ရှိ repo ရဲ့ နည်းလမ်း (ဂ) အတွက်တော့ **USB camera `MuJoCo Fake Cam` (`/dev/video9`)** ကို သုံးပါတယ်။
အသေးစိတ်ကို [Upward camera stream အသုံးပြုနည်း](./04_upward_camera_stream.md) မှာ ကြည့်နိုင်ပါတယ်။

## $\color{red}{\text{Q4. Digital Air Unit နဲ့ Ground Unit တို့က IP address နဲ့ သွားတာလား?}}$

**SIYI HM30 လို စနစ်မှာ ဟုတ်ပါတယ်။ Air Unit၊ Ground Unit နဲ့ IP camera တို့မှာ IP address အသီးသီးရှိပါတယ်။**
Digital စနစ်တိုင်းရဲ့ input/output နဲ့ network configuration ကတော့ တူညီတာ မဟုတ်ပါ။

- **Camera → Air Unit:** HM30 မှာ Ethernet/IP camera ကို LAN နဲ့ ချိတ်နိုင်ပါတယ်။ HDMI camera ဆို သင့်လျော်တဲ့ HDMI input converter လိုပါတယ်။ Herelink မှာတော့ camera ကို Micro HDMI နဲ့ တိုက်ရိုက်ချိတ်နိုင်ပါတယ်။
- **Air Unit ↔ Ground Unit:** နှစ်ခုကို bind/pair လုပ်ပြီး ထုတ်လုပ်သူရဲ့ digital radio link မှတစ်ဆင့် data ပို့ပါတယ်။ IP data ကို ဒီ wireless link ပေါ်က သယ်နိုင်ပြီး IP address ထည့်တာတစ်ခုတည်းနဲ့ radio pairing မပြီးပါ။
- **Ground Unit → QGC:** Ground Unit မှတစ်ဆင့် ရောက်လာတဲ့ camera stream ကို သက်ဆိုင်ရာ RTSP URL သို့မဟုတ် UDP settings နဲ့ QGC က လက်ခံပါတယ်။ Ground Unit ပေါ်မှာပဲ QGC run တဲ့ပုံစံလည်း ရှိပါတယ်။

ဒီချိတ်ဆက်မှုမှာ IP address သုံးတာက Internet သို့မဟုတ် SIM card လိုတယ်လို့ မဆိုလိုပါ။
စက်တွေကြား local network နဲ့ digital radio link သီးသန့် သုံးနိုင်ပါတယ်။

### $\color{cyan}{\text{ဥပမာ — SIYI HM30 ရဲ့ IP address များ}}$

| Device | Manual မှာ ဖော်ပြထားတဲ့ IP address |
| --- | --- |
| Air Unit | `192.168.144.11` |
| Ground Unit | `192.168.144.12` |
| SIYI handheld ground station ရဲ့ Android system | `192.168.144.20` |
| SIYI gimbal camera | Default `192.168.144.25` |

အထက်ပါအချက်အလက်တွေကို [HM30 User Manual v1.8 — စာမျက်နှာ 131၊ Common IP Addresses](https://res.siyi.biz/oss/other/2026/11/17/HM30_User_Manual_v1_8_f2c6af06.pdf#page=131) မှာ ကြည့်နိုင်ပါတယ်။
Android system IP က သက်ဆိုင်ရာ SIYI handheld ground station အတွက်ဖြစ်ပြီး ကိုယ့် laptop ကို အဲ့ဒီ IP အတိုင်း ပေးရမယ်လို့ မဆိုလိုပါ။

Manual ထဲက SIYI gimbal camera main stream ဥပမာက `rtsp://192.168.144.25:8554/video1` ဖြစ်ပါတယ်။
အဲဒီ camera ကို Ground Station ဘက်က network မှတစ်ဆင့် ရောက်နိုင်ရင် QGC မှာ
`RTSP Video Stream` ရွေးပြီး camera ရဲ့ RTSP URL ကို ထည့်ပါတယ်။
**Air Unit IP၊ Ground Unit IP နဲ့ camera stream URL တို့ကို ခွဲသိဖို့ လိုပါတယ်။**
RTSP path က camera model/firmware အလိုက် ကွာနိုင်လို့ ကိုယ့် camera ရဲ့ manual/label ကို စစ်ပါ။

### $\color{cyan}{\text{ပုံများ — တိုက်ရိုက် markdown ထဲတွင်}}$

**SIYI HM30 — Ground Unit နှင့် Air Unit**

![SIYI HM30 Ground Unit နှင့် Air Unit](images/siyi_hm30.jpg)

*ရင်းမြစ်: [SIYI HM30 Standard Combo (DIYFPV)](https://www.diyfpv.com/product/siyi-hm30-full-hd-digital-image-transmission-system-standard-combo)။ HM30 Ground Unit က သီးခြား module ဖြစ်ပြီး QGC အတွက် laptop/ဖုန်း ချိတ်သုံးနိုင်ပါတယ်။ [SIYI official package list](https://siyi.biz/en/product/image-digital-link/hm30/list/) မှာလည်း ပုံနဲ့ ပစ္စည်းစာရင်း ရှိပါတယ်။*

**Herelink Air Unit 1.1 — ဒရုန်းပေါ်မှာ တပ်တဲ့ဘက်**

![Herelink Air Unit 1.1](images/herelink_air_unit_v1_1.jpg)

**Herelink Controller Unit 1.1 — မြေပြင်ဘက်က ကိုင်တွယ်သုံးတဲ့ဘက်**

![Herelink Controller Unit 1.1](images/herelink_controller_v1_1.jpg)

*ရင်းမြစ်: [Cubepilot Herelink 1.1 Air Unit](https://www.diyfpv.com/product/cubepilot-herelink-air-unit) နှင့် [Cubepilot Herelink 1.1 Radio](https://www.diyfpv.com/product/cubepilot-herelink-controller-unit)။ Herelink ရဲ့ HDMI input၊ Air Unit 1.1 Ethernet interface နဲ့ QGC app ပါဝင်မှုကို [official overview](https://docs.cubepilot.org/herelink/herelink-overview) မှာလည်း ဖော်ပြထားပါတယ်။*

> ပုံဖိုင်တွေကို ဒီ doc နဲ့ တူတဲ့ `.rom_readme/images/` ထဲမှာ သိမ်းထားလို့ remote image မခွင့်ပြုထားတဲ့ viewer မှာတောင် ပြသင့်ပါတယ်။ မပြသေးရင် image path ကို စစ်ပေးပါ။

### $\color{cyan}{\text{အကြမ်းဖျင်း USD စျေးနှုန်း (2026-12-14)}}$

Q4/Q5 မှာ နှိုင်းယှဉ်ထားတဲ့ စနစ်နှစ်ခု (**SIYI HM30**, **Herelink**) အပြင် ပုံလင့်ခ်ပါတဲ့ **Herelink Air Unit / Controller** တစ်ခုချင်းစီရဲ့ ဈေးကိုပါ ထည့်ပေးထားပါတယ်။ ဈေးက ဒေသ၊ ညှိနှိုင်းမှု၊ အခွန်/သင်္ဘောခ ပေါ်မူတည်ပြီး ပြောင်းနိုင်ပါတယ်။

| ပစ္စည်း | အကြမ်းဖျင်း USD | မှတ်ချက် |
| --- | --- | --- |
| SIYI HM30 Standard Kit — Ground Unit + Air Unit + R1M camera | **~$285–$340** | SIYI တရားဝင်ဆိုင်မှာ `$289.98`; အခြားဆိုင်တွေ `$283.53`–`$340.39`။ Fly More / long-range antenna combo ဆို ပိုမြင့်နိုင်ပါတယ်။ |
| Herelink V1.1 Full System — Controller Unit + Air Unit | **~$1,300–$2,200** | IR-LOCK `$2,184`, GetFPV `$1,839.99`, RangeMart `$1,699`, RobotShop `$2,191.99`, Zhisha `$1,300`။ |
| Herelink Air Unit V1.1 တစ်ခုတည်း | **~$850–$1,200** | IR-LOCK/RobotShop ~`$1,035`, UnmannedTech ~`$850`, NW Blue `$1,200`။ |
| Herelink Controller Unit V1.1 တစ်ခုတည်း | **~$1,150–$1,470** | IR-LOCK `$1,149`, RobotShop `$1,191`, SpektreWorks `$1,149.63`, NW Blue `$1,471`။ |

Herelink **V1.0** full kit ကတော့ IR-LOCK မှာ `$699` ရှိပါတယ် — V1.1 ထက် အများကြီး ဈေးသက်သာပေမယ့် feature လည်း နည်းပါတယ်။

ရင်းမြစ်များ: [SIYI official store](https://shop.siyi.biz/products/siyi-hm30-digital-image-transmission), [IR-LOCK Herelink](https://irlock.com/collections/herelink), [GetFPV Herelink V1.1](https://www.getfpv.com/cubepilot-herelink-2-4ghz-long-range-hd-video-transmission-system-v1-1.html), [RobotShop CubePilot](https://www.robotshop.com/collections/cubepilot), [NW Blue](https://nwblue.com/products/herelink-v1-1-controller-unit)။

## $\color{red}{\text{Q5. SIYI HM30 နဲ့ Herelink က အကွာအဝေး ဘယ်လောက်ထိ ရလဲ?}}$

**လက်ရှိ official specifications အရ HM30 က အများဆုံး `20 km`၊ Herelink 1.0/1.1 က FCC အတွက် `20 km`၊ CE / SRRC / MIC အတွက် `12 km` ဖြစ်ပါတယ်။**
အောက်ကကိန်းဂဏန်းတွေက Air Unit နဲ့ Ground Unit ကြား transmission range ဖြစ်ပါတယ်။

| စနစ် | ဖော်ပြထားတဲ့ အများဆုံးအကွာအဝေး | သက်ဆိုင်ရာအခြေအနေ / ရင်းမြစ် |
| --- | --- | --- |
| SIYI HM30 | `20 km` | အတားအဆီးနဲ့ interference မရှိတဲ့အခြေအနေ။ [SIYI official specifications](https://www.siyi.biz/en/product/image-digital-link/hm30/spec/) |
| Herelink 1.0 / 1.1 — FCC | `20 km` | FCC ဒေသဆိုင်ရာ specification။ [CubePilot official overview](https://docs.cubepilot.org/herelink/herelink-overview) |
| Herelink 1.0 / 1.1 — CE / SRRC / MIC | `12 km` | CE / SRRC / MIC ဒေသဆိုင်ရာ specification။ [CubePilot official overview](https://docs.cubepilot.org/herelink/herelink-overview) |

ဒီကိန်းဂဏန်းအရ **HM30 နဲ့ Herelink FCC တို့ရဲ့ ဖော်ပြထားတဲ့ အများဆုံး range က `20 km` စီ တူပါတယ်။**
Herelink ရဲ့ ဒေသဆိုင်ရာ specification မတူရင် range ကလည်း မတူနိုင်လို့ ကိုယ့် unit ရဲ့ version နဲ့ region ကို စစ်ရပါမယ်။

လက်တွေ့ရရှိတဲ့အကွာအဝေးက line of sight၊ antenna တည်နေရာ/ဦးတည်ချက်၊
အဆောက်အဦ/သစ်ပင်/တောင် စတဲ့အတားအဆီး၊ interference နဲ့ video bitrate ပေါ် မူတည်ပါတယ်။
ဒါကြောင့် `20 km` ကို နေရာတိုင်းမှာ video မပြတ်ရမယ့် အာမခံတန်ဖိုးအဖြစ် မယူဆရပါ။
အထက်ပါနှိုင်းယှဉ်ချက်ကို `2026-12-14` တွင် official sources ဖြင့် စစ်ဆေးထားပြီး
လက်ရှိ repo ထဲမှာ hardware range test လုပ်ထားတဲ့ ရလဒ် မဟုတ်ပါ။

## $\color{red}{\text{Q6. Analog FPV စနစ်အတွက် အသုံးအများဆုံး device နှစ်မျိုးက ဘာတွေလဲ? ပုံ၊ အကွာအဝေးနဲ့ USD ဈေး}}$

Analog FPV မှာ hardware က အဓိက **နှစ်ပိုင်း** ရှိပါတယ် — ဒရုန်းပေါ်က **VTX (video transmitter + camera)** နဲ့ မြေပြင်က **FPV goggles (video receiver)**။
အသုံးအများဆုံး ဥပမာအဖြစ် **Holybro Atlatl HV 5.8G 3W VTx** နဲ့ **Eachine EV800D goggles** ကို ရွေးပြပါတယ်။
Analog ဖြစ်လို့ မည်သည့် analog goggle မဆို မည်သည့် analog VTX နဲ့မဆို တွဲသုံးလို့ရပါတယ် — digital စနစ်လို ကုမ္ပဏီအလိုက် ချိတ်ထားမှု (lock-in) မရှိပါဘူး။

### $\color{cyan}{\text{ပုံများ}}$

**1. Holybro Atlatl HV 5.8G 3W VTx — ဒရုန်းပေါ်က ဗီဒီယိုပို့စက်**

![Holybro Atlatl HV 5.8G 3W VTx](images/holybro_atlatl_hv_5_8g_3w_vtx.jpg)

*ရင်းမြစ်: [Holybro official product](https://holybro.com/products/atlatl-3w-vtx)။ 5.8 GHz analog, 7 band / 56 channel, `25 mW / 1.6 W / 2 W / 2.5 W / 3 W` switchable (Pro version မှာ `25 / 400 / 600 / 1600 / 3000 mW`), MMCX antenna connector။*

**2. Eachine EV800D — မြေပြင်က analog FPV goggles**

![Eachine EV800D FPV goggles](images/eachine_ev800d_goggles.png)

*ရင်းမြစ်: [EV800D product listing (DIYFPV)](https://www.diyfpv.com/product/ev800d-5-8g-40ch-diversity-fpv-goggles-with-dvr)။ 5" 800×480 LCD, 5.8 GHz 40CH **diversity receiver**, DVR ပါ၊ မျက်နှာပြင်ကို ဖြုတ်ပြီး monitor အဖြစ်လည်း သုံးနိုင်ပါတယ်။*

> ပုံဖိုင်တွေကို `.rom_readme/images/` ထဲမှာ သိမ်းထားလို့ remote image မခွင့်ပြုထားတဲ့ viewer မှာတောင် ပြသင့်ပါတယ်။

### $\color{cyan}{\text{အကွာအဝေး — Analog 5.8 GHz}}$

Analog မှာ range က VTX ပါဝါထက် **line-of-sight နဲ့ ground-side antenna** ပေါ်မူတည်မှု ပိုများပါတယ်။ အောက်က ကိန်းဂဏန်းတွေက ပွင့်လင်းတဲ့နေရာ၊ clear LOS၊ stock omni antenna နဲ့ ရတဲ့ ခန့်မှန်းတန်ဖိုးတွေ ဖြစ်ပါတယ်။

| VTX ပါဝါ | ခန့်မှန်းအကွာအဝေး | မှတ်ချက် |
| --- | --- | --- |
| `25 mW` | ~`400 m` | Indoor / close range |
| `600 mW` | ~`3 km` | Freestyle, open area |
| `1 W` | ~`5 km` | Long range အစ |
| `2 W` | ~`8 km` | Clear LOS |
| `3 W` (Atlatl HV) + `8–10 dBi` patch antenna | ~`10–20 km+` | ဦးတည်ချက်ရှိတဲ့ high-gain antenna နဲ့မှ ရနိုင်ပါတယ် |

Atlatl HV 5.8G 3W က ပါဝါ 3 W အထိ တက်နိုင်လို့ အထက်က `2 W` ထက် ပိုဝေးရနိုင်ပေမယ့်
**အပူချိန်၊ လေစီးကြောင်းနဲ့ ဒေသဆိုင်ရာ RF စည်းမျဉ်းတွေကို ထည့်တွက်ရပါမယ်**။
EV800D က diversity receiver ပါပေမယ့် stock omni antenna ဖြစ်တော့ 600 mW–1 W VTx နဲ့ ပုံမှန် `1–3 km` လောက်မှာ အဆင်ပြေတတ်ပါတယ်။
သစ်ပင်/အဆောက်အဦ တစ်ခုကတောင် 5.8 GHz ကို သိသိသာသာ ထိခိုက်စေပါတယ်။
`1.2 GHz` analog က 5.8 GHz ထက် ပိုဝေးပြီး အတားအဆီးကို ပိုထိုးဖောက်နိုင်ပေမယ့် နိုင်ငံအလိုက် **လိုင်စင် လိုအပ်တတ်ပါတယ်**။

### $\color{cyan}{\text{ဒရုန်းပေါ်မှာ 3W ပေးနိုင်ပါ့မလား?}}$

ဟုတ်ပါတယ် — ဒရုန်းပေါ်မှာ 3W VTx တပ်လို့ရပါတယ်။ ဒါပေမယ့် **`3W` ဆိုတာ RF ထွက်အား** ဖြစ်ပြီး
ဘက်ထရီကနေ တကယ်ဆွဲတဲ့ DC စွမ်းအင်က ဒီထက်ပိုများပါတယ်။

| အချက် | Atlatl HV 5.8G 3W |
| --- | --- |
| RF output | `3 W` (30 dBm) |
| DC consumption | `1.3 A @ 12 V` ≈ **15.6 W** |
| Input voltage (Standard) | `2–6S` ≈ 7–36 V |
| Input voltage (Pro) | `9–28 V` |
| အပူထွက်နှုန်း | ~`12 W` လောက် အပူအဖြစ် ကျန်တယ် |

- **4S ဒရုန်း** ဆို VBAT/PDB ကနေ တိုက်ရိုက်ကျွေးလို့ရပါတယ် — 5V BEC မလိုပါဘူး။
  1S whoop လို အငယ်စားဆို voltage မမီလို့ မရပါဘူး။
- မော်တာတစ်လုံးက `100 W+` ဆွဲတတ်တော့ `15 W` က နည်းပါးပါတယ်။
  ဒါပေမယ့် **ကြိုးအရွယ်၊ PDB/BEC current rating နဲ့ fuse** ကိုတော့ စစ်ပါ။
- **အပူက အဓိက ပြဿနာ** ဖြစ်ပါတယ် — heatsink / လေစီးကြောင်း လိုပါတယ်။
  **Antenna မတပ်ဘဲ 3W နဲ့ မဖွင့်ပါနဲ့**၊ VTx ပျက်နိုင်ပါတယ်။
- 3W က **GPS နဲ့ 2.4 GHz RC receiver ကို အနှောင့်အယှက်** ပေးတတ်တယ်။
  Antenna တွေ ခွဲထားပါ၊ polarization (RHCP) တူအောင်ထားပါ။
  Long-range ဆို `900 MHz / 433 MHz` control link က ပိုစိတ်ချရပါတယ်။
- **ဥပဒေရေးရာ:** 5.8 GHz မှာ `25 mW` ပဲ license-free ခွင့်ပြုတဲ့ နိုင်ငံတွေ ရှိပါတယ်။
  3W မသုံးခင် သင့်နိုင်ငံရဲ့ amateur radio / FPV စည်းမျဉ်းကို စစ်ပါ။

လက်တွေ့မှာ **600 mW–1 W** က ပုံမှန် freestyle အတွက် လုံလောက်ပါတယ်။
**3 W** က မြေပြင်ဘက် high-gain patch/helical antenna ရှိပြီး clear LOS ရှိမှသာ အကျိုးရှိပါတယ် —
မဟုတ်ရင် အပူနဲ့ interference ပဲ ပိုရတတ်တယ်။

### $\color{cyan}{\text{အကြမ်းဖျင်း USD စျေးနှုန်း (2026-12-14)}}$

| Device | အကြမ်းဖျင်း USD | မှတ်ချက် |
| --- | --- | --- |
| Holybro Atlatl HV 5.8G 3W VTx | **~$45–$90** | Holybro တရားဝင်ဆိုင်မှာ `$59.99` (လက်ရှိ out of stock); အခြားဆိုင်တွေ `$43.77`–`$87.99`။ |
| Eachine EV800D goggles | **~$85–$230** | Budget guide တွေမှာ `~$85–$100`; retailer listing တွေ `$145.65`–`$266.33` (PyroDrone `$229.99`, RaceDayQuads `$159.99`)။ |
| ၂ ခုတွဲ (VTX + goggles) | **~$130–$320** | **ကင်မရာ၊ ကေဘယ်၊ antenna အပို မပါပါ**။ |

ဈေးက ဒေသ၊ stock၊ bundle နဲ့ အခွန်/သင်္ဘောခပေါ် မူတည်ပြီး ပြောင်းနိုင်ပါတယ်။
`2026-12-14` တွင် ရရှိနိုင်တဲ့ retailer / guide တွေကို အခြေခံထားပြီး ဒီ repo ထဲမှာ တိုင်းတာထားတဲ့ hardware test ရလဒ် မဟုတ်ပါ။

ရင်းမြစ်များ: [Holybro Atlatl HV 3W](https://holybro.com/products/atlatl-3w-vtx), [FPV-DB Atlatl spec](https://fpv-db.com/vtx/holybro-atlatl-hv-5-8g-3w-vtx/), [DIYFPV EV800D](https://www.diyfpv.com/product/ev800d-5-8g-40ch-diversity-fpv-goggles-with-dvr), [Analog VTX range guide 2026](https://blog.uavmodel.com/fpv-vtx-power-and-range-guide-2026-from-25mw-to-2w-real-world-numbers/), [1.2 GHz FPV guide](https://oscarliang.com/1-2ghz-fpv-guide/), [FPV goggles 2026 guide](https://www.dronezon.com/drone-reviews/fpv-goggles-for-drones-to-experience-the-thrill-of-flying/)။

## $\color{red}{\text{Q7. Analog FPV ကို PC/QGC နဲ့ ချိတ်လို့ရတဲ့ receiver gadget ရှိလား?}}$

**ရှိပါတယ်။** Analog VTX က CVBS (composite video) ပို့တာမို့ PC ထဲ ထည့်ဖို့ **5.8 GHz analog VRX + USB/UVC interface** လိုပါတယ်။
လက်ရှိ **QGroundControl (master, 2026-12-14)** မှာ **USB camera ကို တိုက်ရိုက် video source အဖြစ် ရွေးလို့ရပါပြီ** — ဒါကြောင့် QGC ကို အကြီးအကျယ် ပြန်ရေးစရာ မလိုတော့ပါဘူး။

### $\color{cyan}{\text{အဆင်အပြေးဆုံး — USB/UVC analog FPV receiver dongle}}$

**Eachine ROTG02 — 5.8G 150CH UVC OTG FPV Receiver**

![Eachine ROTG02 USB FPV receiver](images/eachine_rotg02_usb_receiver.jpg)

*ရင်းမြစ်: [Eachine official product page](https://www.eachine.com/Eachine-ROTG02-UVC-OTG-5_8G-150CH-Dual-Antenna-Audio-FPV-Receiver-for-Android-Tablet-Smartphone-p-1063.html)။ 5.8 GHz, 150CH auto-search, dual antenna, audio ပါ၊ ကြော်ငြာထားတဲ့ latency ~`100 ms`။ PC/Android နဲ့ USB/UVC အနေနဲ့ ချိတ်နိုင်ပါတယ်။*

- USB ကနေ **UVC webcam** အဖြစ် ပေါ်တယ် → QGC ရဲ့ `Settings → Video → Source` dropdown ထဲ ကင်မရာနာမည်နဲ့ ပေါ်လာမယ်။
- **USB Camera Format** မှာ `MJPEG` (CPU decode လို) သို့မဟုတ် `YUYV` / `NV12` (decode မလိုပေမယ့် USB bandwidth ပိုသုံး) ရွေးနိုင်ပါတယ်။
- ဈေး: Banggood `$26.99`, Eachine official `$37.99`, တခြားဆိုင် `$83.00` → **~$27–$85** (အများအားဖြင့် ~$30–$50)။
- မှတ်ရန်: Atlatl HV မှာ 7 band (A/B/E/F/R/L/X) ရှိလို့ **VTX channel ကို dongle လက်ခံနိုင်တဲ့ channel နဲ့ တူအောင်** သတ်မှတ်ပါ။ 150CH က 5.8 GHz အများစုကို လွှမ်းခြုံပေမယ့် နှစ်ဘက်လုံး channel တူမှ အဆင်ပြေပါတယ်။

### $\color{cyan}{\text{အခြားနည်း — AV-out VRX + USB capture card}}$

EV800D မှာ **AV input ပါပေမယ့် AV/video output မပါပါ** — DVR/SD card နဲ့ပဲ မှတ်နိုင်တယ်။
ဒါကြောင့် goggles ကို PC အတွက် source အဖြစ် မယူပါနဲ့။ အစားအစား:

- 5.8 GHz analog VRX module (AV out) → **CVBS → USB capture card** → PC ထဲ UVC device အဖြစ် ပေါ်လာတယ်။
- Capture card ဥပမာ: [DVCan CVBS→USB](https://dvcan.com/products/cvbs-to-usb-video-capture-converter-analog-av-video-input-to-usb) — `$38`, `800×600@30 fps` MJPEG, UVC, `<0.7 W`။ ဈေးချိုတဲ့ generic card တွေ `$10–$30` လည်း ရှိပါတယ်။
- QGC က ဒီကိုလည်း အထက်ပါအတိုင်း **USB camera** အဖြစ်ပဲ ယူပါတယ်။

### $\color{cyan}{\text{QGC ဘက်မှာ ဘာလုပ်ရမလဲ}}$

1. **QGC version စစ်ပါ** — လက်ရှိ build ဆို `Settings → Video → Source` ထဲမှာ USB camera နာမည်ပါတယ်။ ဒါဆို dongle တပ်ပြီး ရွေးရုံပါ။
2. **Format** — `USB Camera Format` ကနေ `MJPEG` (CPU decode) ဒါမှမဟုတ် `YUYV/NV12` (USB bandwidth ပိုသုံး, decode မလို) ရွေးပါ။
3. **Latency** — `Low Latency Mode` ဖွင့်ပါ။ QGC ရဲ့ stream အတွက် default RTP jitter `80 ms` ဖြစ်ပြီး analog dongle ကိုယ်တိုင် ~`100 ms` ရှိတယ်။
4. **Interlace** — QGC docs အရ GStreamer က `576i` interlaced ကို deinterlace မလုပ်တော့ ရွေ့လျားနေတဲ့ အစွန်းတွေ သွား (comb) ဖြစ်တတ်တယ် — encoder က progressive ပို့နိုင်ရင် ပြောင်းပါ။

**အဟောင်း QGC (USB camera source မပါရင်)** — QGC ကို ပြန်ရေးစရာမလိုဘဲ ယခင် `:5600` pipeline ကို ပြန်သုံးနိုင်ပါတယ် (လက်ရှိ code မှာတော့ v4l2 default ဖြစ်ပါတယ်)။
USB dongle ကို V4L2 ကနေဖတ်ပြီး H.264/RTP အဖြစ် ပြောင်းပို့ရုံပါ:

```bash
gst-launch-1.0 v4l2src device=/dev/video0 ! \
  video/x-raw,format=YUY2,width=640,height=480,framerate=30/1 ! \
  videoconvert ! x264enc tune=zerolatency bitrate=2000 ! \
  rtph264pay config-interval=1 pt=96 ! \
  udpsink host=127.0.0.1 port=5600
```

ပြီးရင် QGC မှာ `Source = UDP h.264`, `UDP URL = 0.0.0.0:5600` ရွေးပါ — ဒါက ယခင် UDP video path ဖြစ်ပါတယ်။

**QGC ကို တကယ် ပြန်လုပ်ချင်ရင်တော့** decoder အသစ်ရေးစရာမလိုဘဲ
[VideoManager.cc](https://github.com/Mavlink/qgroundcontrol/blob/master/src/VideoManager/VideoManager.cc) ထဲက
`UVCCameraController` / `VideoStreamController` ကို အခြေခံပြီး တိုးချဲ့တာ ပိုသင့်တော်ပါတယ်။

ရင်းမြစ်များ: [QGC Video settings docs](https://docs.qgroundcontrol.com/master/en/qgc-user-guide/settings_view/video.html), [Eachine ROTG02](https://www.eachine.com/Eachine-ROTG02-UVC-OTG-5_8G-150CH-Dual-Antenna-Audio-FPV-Receiver-for-Android-Tablet-Smartphone-p-1063.html), [Banggood ROTG02 price](https://www.banggood.com/Eachine-ROTG02-UVC-OTG-5_8G-150CH-Diversity-Audio-FPV-Receiver-for-Android-Tablet-Smartphone-p-1242422.html), [ROTG02 setup/limits review](https://www.unmannedtechshop.co.uk/blogs/knowledge-base/eachine-rotg02-android-fpv-receiver-setup-review), [DVCan CVBS capture card](https://dvcan.com/products/cvbs-to-usb-video-capture-converter-analog-av-video-input-to-usb), [EV800D spec](https://www.diyfpv.com/product/ev800d-5-8g-40ch-diversity-fpv-goggles-with-dvr)။

## $\color{red}{\text{Q8. QGC ရဲ့ camera view ထဲမှာပဲ detector ထည့်လို့ရမလား?}}$

**ရပါတယ် — ဒါက အဆင်အပြေးဆုံး နည်းပါပဲ။** အရင် `/dev/video0` ကို နှစ်ခါဖွင့်ရတယ်လို့ ရေးထားတာ ငါ့နားလည်မှုလွဲတာပါ — အဲဒီစာပိုဒ်နဲ့ `tee` / `appsink` / `v4l2loopback` အကြံပြုချက်တွေကို ဖယ်လိုက်ပါပြီ။
သင်လုပ်ချင်တာက **QGC ကိုယ်တိုင် frame ကို ဖတ်ပြီး သူ့ camera view ထဲမှာပဲ detection result တွေ ထပ်ပြတာ** မှန်ပါတယ်။ ဒါဆို capture က QGC တစ်ခုတည်းကပဲ လုပ်နေတော့ UVC device ကို နှစ်ခါဖွင့်စရာ မလိုပါဘူး။

### $\color{cyan}{\text{ဘယ်နေရာမှာ ကိုင်ရမလဲ}}$

လက်ရှိ QGC master (2026-12-14) မှာ decoded frame တွေက ဒီလမ်းအတိုင်း သွားပါတယ်:

1. `VideoManager` → `mainSource()` (`VideoStreamController`) → `receiver()` (`VideoReceiver`)။
2. `VideoReceiver::videoSink()` က **QML `VideoOutput` ရဲ့ `QVideoSink`** ကို ပြန်ပေးတယ်။
3. QtMultimedia backend က `QVideoSink::videoFrameChanged` ကို ဖတ်ပြီး display/recording လုပ်တယ်။ GStreamer backend ကလည်း `QGCQVideoSinkController` ကနေ အဲ့ဒီ `QVideoSink` ထဲပဲ ပို့ပေးတယ်။
4. Detector အတွက် အကောင်းဆုံး hook က **အဲ့ဒီ `QVideoSink` ကိုပဲ ထပ်နားထောင်တာ** ဖြစ်ပါတယ် — viewer နဲ့ detector က တူညီတဲ့ decoded frame ကို မျှသုံးတာပါ။

```cpp
// QGC extension: detector ကို frame source နဲ့ ချိတ်ပုံ
VideoReceiver* rx = videoManager->mainSource()->receiver();
if (QVideoSink* sink = rx ? rx->videoSink() : nullptr) {
    connect(sink, &QVideoSink::videoFrameChanged,
            detector, &Detector::onFrame);
}
```

`Detector::onFrame(const QVideoFrame& frame)` ထဲမှာ `frame.toImage()` နဲ့ `QImage` ပြောင်းပြီး `cv::Mat` / ONNX tensor ဆီ ပို့နိုင်ပါတယ်
(QGC ရဲ့ [VideoScreenshot.cc](https://github.com/Mavlink/qgroundcontrol/blob/master/src/VideoManager/Receiver/VideoScreenshot.cc) မှာလည်း အဲဒီနည်းပဲ သုံးထားတယ်)။
GPU frame ဆို `map()` လိုတတ်တယ်၊ ပြီးရင် **copy မလုပ်ဘဲ worker thread ဆီ မပို့ပါနဲ့** — `SharedVideoFrame` လို မျှသုံးပုံစံကို လိုက်နာပါ။
GUI thread မှာ inference မလုပ်ပါနဲ့ — queue တစ်ခုပေးပြီး နောက်ဆုံးရောက်တဲ့ frame ကိုပဲ ကိုင်တာက latency အတွက် ပိုကောင်းပါတယ်။

### $\color{cyan}{\text{Camera view ပေါ်မှာ ပြပုံ}}$

- C++ detector က `Q_PROPERTY(QVariantList detections ...)` (သို့မဟုတ် `QAbstractListModel`) ထုတ်ပေးပါ။
- `src/VideoManager/Qml/VideoView.qml` / `VideoStreamOutput.qml` ထဲက `VideoOutput` ပေါ်မှာ `Repeater` / `Canvas` overlay တစ်ခု ထပ်ထားပြီး bounding box, class, confidence တွေ ဆွဲပါ။ နမူနာအဖြစ် ရှိပြီးသား `TelemetryOverlayText` နဲ့ `ThermalVideoOverlay` ကို ကြည့်နိုင်ပါတယ်။
- Result တွေကို MAVLink / UDP / ROS 2 နဲ့ ပြန်ပို့ချင်ရင်လည်း detector ကနေပဲ လုပ်ပါ — **QGC viewer ကတော့ အရင်အတိုင်း ဗီဒီယို ပြနေမယ်**။

### $\color{cyan}{\text{Detection အတွက် လက်တွေ့ အချက်များ}}$

- **Frame format:** QGC က ပြီးဆုံး decoded `QVideoFrame` ကို ပေးတာမို့ detector က `YUYV` / `MJPEG` ကို ထပ်စိတ်စရာ မလိုပါဘူး။
- **Resolution/FPS:** analog CVBS ကိုယ်တိုင်က 480i/576i မို့ `640×480@30` နဲ့ စတင်တာ လုံလောက်ပါတယ် — `800×600` က အချက်အလက် ပိုမပေးပါဘူး။
- **Model:** ပထမအဆင့်အနေနဲ့ `YOLOv8n/YOLOv11n` (ONNX/TensorRT) သို့မဟုတ် landing pad အတွက် OpenCV `ArUco/AprilTag` ကို စမ်းနိုင်ပါတယ်။
- **Latency:** ROTG02 ~`100 ms` + inference ပဲ ပါတယ်။ အရင် `tee → x264 → UDP` စာပိုဒ်က ထပ်ဆင့် encode/decode ဖြစ်နေလို့ ဖယ်လိုက်တာပါ — QGC ထဲ hook လုပ်ရင် အဲဒီအဆင့် ပျောက်သွားတယ်။ QGC မှာ `Low Latency Mode` ဖွင့်ပါ။
- **Interlace:** `576i` ကို GStreamer က deinterlace မလုပ်တော့ ရွေ့လျားနေတဲ့ အစွန်းတွေ သွား (comb) ဖြစ်တတ်တယ် — သေးငယ်တဲ့ object detection ကို ထိခိုက်နိုင်လို့ QGC display/encoder က progressive ပို့နိုင်ရင် ပြောင်းပါ။
- **Compute:** 640×480@30 မှာ GPU (Jetson/RTX) ဆို 30 FPS+ ရနိုင်ပြီး CPU-only ဆို 5–15 FPS လောက်ပဲ မျှော်လင့်ပါ။ Inference ကို capture thread ကနေ ခွဲထားပြီး run ပါ။

ဒီ repo ထဲမှာ detector မရှိသေးပါ — **QGC source tree ထဲ အသစ်ထည့်ရမယ့် component** အဖြစ် မှတ်ထားပါ။ ဒီ repo ရဲ့ `/dev/video9` sender နဲ့ ဘာမှ မဆိုင်ပါဘူး။

ရင်းမြစ်များ: [QGC VideoReceiver](https://github.com/Mavlink/qgroundcontrol/blob/master/src/VideoManager/Receiver/VideoReceiver.h), [QtMultimediaVideoReceiver.cc](https://github.com/Mavlink/qgroundcontrol/blob/master/src/VideoManager/QtMultimedia/QtMultimediaVideoReceiver.cc), [QGCQVideoSinkController](https://github.com/Mavlink/qgroundcontrol/blob/master/src/VideoManager/GStreamer/Sink/QGCQVideoSinkController.h), [VideoStreamController](https://github.com/Mavlink/qgroundcontrol/blob/master/src/VideoManager/Streams/VideoStreamController.h), [VideoScreenshot.cc](https://github.com/Mavlink/qgroundcontrol/blob/master/src/VideoManager/Receiver/VideoScreenshot.cc), [QGC VideoView.qml](https://github.com/Mavlink/qgroundcontrol/blob/master/src/VideoManager/Qml/VideoView.qml), [Qt QVideoSink](https://doc.qt.io/qt-6/qvideosink.html), [Ultralytics YOLO predict](https://docs.ultralytics.com/modes/predict/)။

## $\color{red}{\text{Q9. MuJoCo video stream ကို /dev/videoX အဖြစ် publish လုပ်လို့ရမလား?}}$

**ဖြစ်နိုင်ပါတယ်။** MuJoCo core ကို ပြင်စရာ မလိုဘဲ ဒီ repo ထဲက `UpwardVideo` ရဲ့ GStreamer command ကိုပဲ ပြောင်းရမယ်။ **ဒီအတိုင်း implement လုပ်ပြီးပါပြီ** — `--video` က `/dev/video9` ကို default အဖြစ် ထုတ်ပါတယ်။

### $\color{cyan}{\text{လက်ရှိနဲ့ ပြောင်းမယ့် pipeline}}$

- ယခင်: `fdsrc → rawvideoparse → videoconvert → x264enc → rtph264pay → multiudpsink :5600`
- အသစ်: `fdsrc → rawvideoparse → videoconvert → video/x-raw,format=YUY2,width=640,height=480,framerate=30/1 → v4l2sink device=/dev/video9 sync=false`
- `v4l2loopback` က virtual V4L2 capture device ဖန်တီးပေးတယ်။ QGC က `/dev/video9` ကို **USB camera** အဖြစ် မြင်ပြီး `Settings → Video → Source` ထဲကနေ ရွေးလို့ရတယ်။
- Q8 ထဲက detector hook ကလည်း အတူတူပဲ သုံးလို့ရတယ် — QGC က device ကို ပိုင်ပြီး detector က သူ့ `QVideoSink` ကိုပဲ နားထောင်တယ်။

### $\color{cyan}{\text{ပထမအဆင့် setup}}$

```bash
cd ~/Desktop/Git/catchy_aerial_interception
sudo modprobe v4l2loopback video_nr=9 card_label="MuJoCo Fake Cam" exclusive_caps=1
v4l2-ctl --list-devices
v4l2-ctl -d /dev/video9 --list-formats-ext
```

ဒီစက်မှာ module ရှိပြီးသားပါ (`/lib/modules/.../v4l2loopback.ko`)၊ GStreamer `v4l2sink` plugin လည်း ရှိပါတယ် (`gst-plugins-good 1.20.3`)။

### $\color{cyan}{\text{သတိပြုရန်}}$

- `exclusive_caps=1` မထားရင် QGC က format လွဲပြီး အစိမ်း/မည်း ထွက်တတ်တယ် — QGC ရဲ့ `USB Camera Format` ကို loopback caps နဲ့ တူအောင်ထားပါ။
- `/dev/video9` ကိုလည်း **တစ် process ပဲ** ပိုင်နိုင်တယ် — viewer + detector ကို Q8 အတိုင်း QGC ထဲမှာပဲ ထားရမယ်။
- `:5600` UDP path ကို ဖျက်စရာ မလိုပါဘူး။ QGC source ကို virtual camera ပြောင်းလိုက်ရင် UDP stream ပြတာ ရပ်သွားမယ်။ နှစ်ခုလုံး လိုချင်ရင် capture တစ်ခုကနေ `tee` နဲ့ UDP + `v4l2sink` ခွဲပို့နိုင်တယ် — ဒါက device နှစ်ခါဖွင့်တာ မဟုတ်ပါဘူး။
- Raw `YUY2 640×480@30` က ~`18 MB/s` userspace→kernel copy ဖြစ်တယ်။ PC မှာ အဆင်ပြေပေမယ့် `sync=false` ထားပြီး latency စစ်ရမယ်။
- Android QGC က ဒီ virtual device ကို မမြင်ပါဘူး — **Linux host ပဲ** အဆင်ပြေတယ်။
- `modprobe` အတွက် sudo လိုတယ်။ Secure Boot ဖွင့်ထားရင် unsigned module ကို ငြင်းနိုင်တယ် — အဲဒီအခါ sign/MOK လုပ်ရမယ်။

ရင်းမြစ်များ: [v4l2loopback](https://github.com/umlaeute/v4l2loopback), [GStreamer v4l2sink](https://gstreamer.freedesktop.org/documentation/video4linux2/v4l2sink.html), [QGC Video settings docs](https://docs.qgroundcontrol.com/master/en/qgc-user-guide/settings_view/video.html)။

## $\color{red}{\text{Q10. Python code design ကို /dev/video9 အတွက် ဘယ်လို ပြင်ဆင်သင့်လဲ?}}$

**သီးခြား thread ပေါ်မှာပဲ ထားပါ။** ဒါပေမယ့် thread အသစ် ထပ်မလိုဘဲ ရှိပြီးသား `upward-video` worker ကိုပဲ ပြန်သုံးတာ အကောင်းဆုံးပါ။

### $\color{cyan}{\text{လက်ရှိ design က အခြေခံကောင်းပြီးသား}}$

- `submit()` က physics thread ကနေ `MjState` တစ်ခုပဲ copy လုပ်တယ်။ `queue.Queue(maxsize=1)` + `next_frame` rate limit ရှိလို့ **အဟောင်းကို drop** လုပ်တယ် — queue က ဘယ်တုန်းကမှ မပွဘူး။
- `Renderer.update_scene()` / `renderer.render()` နဲ့ `gst-launch` stdin write က အားလုံး `_run()` thread ထဲမှာ။
- Viewer က UI thread မှာ 60 Hz နဲ့ `_render()` လုပ်ပြီး physics က သူ့ `px4-mujoco-physics` thread မှာ သီးခြား လည်နေတယ်။

ဒါကြောင့် `/dev/video9` ထည့်ရုံနဲ့ physics/viewer က တိုက်ရိုက် နှေးသွားမှာ မဟုတ်ပါဘူး။

### $\color{cyan}{\text{/dev/video9 အတွက် အနည်းဆုံး ပြောင်းရမယ့်ပုံစံ}}$

- `UpwardVideo.command` ရဲ့ **tail တစ်ခုပဲ** ပြောင်းပါ: `fdsrc fd=0 → rawvideoparse → videoconvert → video/x-raw,format=YUY2,width=640,height=480,framerate=30/1 → v4l2sink device=/dev/video9 sync=false async=false`။
- `fdsrc` + stdin pipe ပုံစံ အတူတူပဲ — `x264enc`, `rtph264pay`, `multiudpsink` ဖယ်လိုက်ရုံ။
- `sync=false` က GStreamer clock ကြောင့် စောင့်နေတာကို ကာကွယ်ပါတယ်။
- `close()` ကလည်း အရင်အတိုင်း subprocess terminate + worker join ပဲ။

### $\color{cyan}{\text{ဘာလို့ lag မဖြစ်သလဲ}}$

- `v4l2sink` က နှေးနေရင် **ပိတ်တာက `_run()` thread ပဲ** ဖြစ်တယ်။ Physics thread က `submit()` ကနေ ဆက်သွားပြီး နောက်ထပ် state အသစ်က အဟောင်းကို queue ထဲမှာ overwrite လုပ်တယ် — HIL sensor `250 Hz` / actuator receive ကို မထိဘူး။
- GStreamer က **subprocess** ဖြစ်တော့ Python GIL ကို မကိုင်ဘူး။
- Viewer က `self.lock` ကို 60 Hz မှာ ကိုင်နေပေမယ့် video render က `copy.copy(model)` နဲ့ သီးခြား renderer မို့ scene နဲ့ မတိုက်ဘူး။

### $\color{cyan}{\text{ထပ်လုပ်လို့ကောင်းတဲ့ အသေးစား optimizations}}$

1. `video.submit()` ကို `FollowViewer._simulate()` ထဲက `with self.lock:` **အပြင်ဘက်** ရွှေ့ပါ — state copy က အလွန်သေးပေမယ့် scene lock ထဲမှာ မထားတာ ပိုသန့်တယ်။
2. တိုင်းတာပြီးမှ ဒုတိယ writer thread ထည့်ပါ — renderer thread က frame ကို `queue(maxsize=1)` ထဲထည့်၊ writer thread က stdin ကို သီးသန့်ကိုင်။ **stdin write က တကယ် နှေးမှသာ လိုတယ်**၊ အခုအဆင့်မှာ မလိုအပ်သေးဘူး။
3. Startup မှာ `/dev/video9` ရှိမရှိနဲ့ caps ညှိနှိုင်းမှုကို စစ်ပြီး error ပြပါ (လက်ရှိ `15 s` ready timeout နဲ့ တွဲပြီး)။
4. `:5600` UDP path ကို နောင်မှ ပြန်ထည့်ပြီး `v4l2` နဲ့ **နှစ်ခုလုံး** လိုရင် Python မှာ writer နှစ်ခု မဟုတ်ဘဲ GStreamer `tee` တစ်ခုတည်းကနေ ခွဲပို့ပါ။

### $\color{cyan}{\text{Thread map}}$

| Thread / process | လုပ်ငန်း |
| --- | --- |
| `px4-mujoco-physics` | `mj_step`, HIL sensors, actuators |
| GLFW UI | Viewer draw, `60 Hz` |
| `upward-video` | Offscreen render + GStreamer stdin write |
| `gst-launch-1.0` subprocess | `v4l2sink` → `/dev/video9` |
| QGC (နောင်မှာ) | `QVideoSink` + detector (Q8 အတိုင်း) |

**ဒီ design အတိုင်း implement လုပ်ပြီးပါပြီ** — `UpwardVideo` က v4l2sink ကို default အဖြစ် သုံးပါတယ်။

ရင်းမြစ်များ: [upward_video.py](../src/mujoco_4-1-2_px4_1-17_sim/rom_px4_mujoco_adapter/upward_video.py), [sitl_transport.py](../src/mujoco_4-1-2_px4_1-17_sim/rom_px4_mujoco_adapter/sitl_transport.py), [follow_viewer.py](../src/mujoco_4-1-2_px4_1-17_sim/rom_px4_mujoco_adapter/follow_viewer.py), [GStreamer v4l2sink](https://gstreamer.freedesktop.org/documentation/video4linux2/v4l2sink.html)။

## $\color{red}{\text{Q11. sudo modprobe က ဘာလို့ လုပ်ရတာလဲ?}}$

**`v4l2loopback` က kernel module ဖြစ်လို့ပါ။** `/dev/video9` ဆိုတာ Python ဖန်တီးတဲ့ file မဟုတ်ဘဲ kernel က ပေးအပ်တဲ့ virtual V4L2 capture device ဖြစ်တယ်။ Kernel space ထဲ module ထည့်တာဆိုတော့ root privilege လိုပါတယ်။ Python/GStreamer ကတော့ module load ပြီးရင် အဲ့ဒီ device ပေါ်ကို frame ရေးရုံပဲ — sudo မလိုပါဘူး။

### $\color{cyan}{\text{modprobe parameters တွေရဲ့ အဓိပ္ပာယ်}}$

```bash
cd ~/Desktop/Git/catchy_aerial_interception
sudo modprobe v4l2loopback video_nr=9 card_label="MuJoCo Fake Cam" exclusive_caps=1
```

| Parameter | ရည်ရွယ်ချက် |
| --- | --- |
| `video_nr=9` | `/dev/video9` device node ဖန်တီးပေးတယ်။ |
| `card_label="MuJoCo Fake Cam"` | QGC `Video Source` dropdown မှာ ပြမယ့်နာမည်။ |
| `exclusive_caps=1` | Format တစ်ခုတည်းပဲ advertise လုပ်တယ် — QGC/Chrome က လွဲညှိပြီး အစိမ်း/မည်း frame မပြအောင်။ |

### $\color{cyan}{\text{ဘယ်အချိန်လုပ်ရမလဲ၊ ဘယ်လောက်ကြာလဲ}}$

- Boot တိုင်း တစ်ကြိမ် လိုပါတယ်။ Reboot လုပ်ရင် module ပြန်ကျသွားတယ်။
- ဖယ်ချင်ရင် `sudo modprobe -r v4l2loopback` သုံးပါ။
- Module မရှိရင် `/dev/video9` မပေါ်ဘူး — `v4l2sink` က device မတွေ့လို့ GStreamer ထွက်သွားပြီး `UpwardVideo` က error ပြပါတယ်။

### $\color{cyan}{\text{စိတ်မထောင့်ရန်}}$

- Simulator တစ်ခုလုံးကို root အဖြစ် မ run ပါနဲ့ — module load အတွက်ပဲ sudo လိုတယ်။
- Device permission (`root:video`, `660`) ရှိရင် user က `video` group ထဲပါရမယ်။ မပါရင် `sudo usermod -aG video $USER` ပြီး login ပြန်ဝင်ပါ။
- Kernel နဲ့ module version ကိုက်ရမယ်။ ဒီစက်မှာ `/lib/modules/6.8.0-149-generic/kernel/v4l2loopback/v4l2loopback.ko` ရှိပါတယ်။
- Secure Boot ဖွင့်ထားရင် unsigned module ကို ငြင်းနိုင်တယ် — အဲဒီအခါ module ကို sign လုပ်ပြီး MOK ထည့်ရမယ်။
- Pure userspace နည်း မရှိပါဘူး — QGC က V4L2 device ကိုပဲ USB camera အဖြစ် မျှော်လင့်တာမို့ kernel module က လိုအပ်တယ်။

ရင်းမြစ်များ: [v4l2loopback](https://github.com/umlaeute/v4l2loopback), [modprobe manual](https://man7.org/linux/man-pages/man8/modprobe.8.html), [GStreamer v4l2sink](https://gstreamer.freedesktop.org/documentation/video4linux2/v4l2sink.html)။

## $\color{red}{\text{Q12. Simulation run တိုင်း modprobe လုပ်ရမလား?}}$

**မဟုတ်ပါဘူး — simulation run တိုင်း မဟုတ်ဘဲ `boot` တိုင်း တစ်ကြိမ်ပဲ လိုပါတယ်။**

`v4l2loopback` က kernel ထဲ load ဖြစ်နေတာမို့ tmux session ပိတ်/ပြန်ဖွင့်၊ Python process ပြန်စ၊ QGC ပြန်ဖွင့်တာတွေကြောင့် ပြန်ကျသွားမှာ မဟုတ်ပါဘူး။ `/dev/video9` ဆက်ရှိနေမယ်။

### $\color{cyan}{\\text{Module ရှိနေပြီလား စစ်နည်း}}$

```bash
lsmod | grep v4l2loopback
v4l2-ctl --list-devices
```

`MuJoCo Fake Cam` နဲ့ `/dev/video9` ပေါ်နေရင် `modprobe` ထပ်မလုပ်ဘဲ simulation ကို တိုက်ရိုက် run လို့ရပါတယ်။

### $\color{cyan}{\\text{ထပ်လုပ်ရမယ့်အချိန်}}$

| အခြေအနေ | လုပ်ရမယ့်အရာ |
| --- | --- |
| Computer ကို reboot လုပ်ပြီး | `sudo modprobe v4l2loopback video_nr=9 card_label="MuJoCo Fake Cam" exclusive_caps=1` ပြန်လုပ်ပါ။ |
| `sudo modprobe -r v4l2loopback` လုပ်ထား | ပြန် load လုပ်ပါ။ |
| Kernel upgrade လုပ်ထား | Module အသစ်အတွက် ပြန် load လုပ်ပါ။ |

### $\color{cyan}{\\text{Parameter ပြောင်းချင်ရင်}}$

Module load ဖြစ်နေပြီးသားဆို `modprobe` ကို ထပ်ခေါ်ရုံနဲ့ parameter အသစ် မကျသွားပါဘူး။ အရင် unload လုပ်ပြီးမှ ပြန် load ရပါတယ်။ Unload မလုပ်ခင် QGC နဲ့ video sender ကို ပိတ်ထားပါ။

### $\color{cyan}{\\text{Boot တိုင်း အလိုအလျောက် load ချင်ရင်}}$

`modules-load.d` က module နာမည်ပဲ ယူတာမို့ option တွေကို `modprobe.d` ထဲ သီးခြားထည့်ရပါတယ်။

```bash
echo 'v4l2loopback' | sudo tee /etc/modules-load.d/v4l2loopback.conf
echo 'options v4l2loopback video_nr=9 card_label="MuJoCo Fake Cam" exclusive_caps=1' | sudo tee /etc/modprobe.d/v4l2loopback.conf
```

ပြီးရင် reboot လုပ်စစ်ပါ။ လောလောဆယ်တော့ လက်စွဲအတိုင်း တစ်ကြိမ် load ပြီးရင် လုံလောက်ပါတယ်။

ရင်းမြစ်များ: [modules-load.d manual](https://www.freedesktop.org/software/systemd/man/latest/modules-load.d.html), [modprobe.d manual](https://man7.org/linux/man-pages/man5/modprobe.d.5.html), [v4l2loopback](https://github.com/umlaeute/v4l2loopback)။

## $\color{red}{\text{Q13. QGroundControl မှာ ဘာပြောင်းရမလဲ?}}$

**QGC ကို UDP receiver အဖြစ် မဟုတ်ဘဲ USB camera receiver အဖြစ် ပြောင်းရပါတယ်။** Sender က `/dev/video9` ကို virtual webcam အဖြစ် ရေးပေးနေလို့ QGC က V4L2 device ကို ဖတ်ရပါမယ်။

### $\color{cyan}{\text{ပြောင်းရမယ့် settings}}$

QGC → **Application Settings → Video** (သို့မဟုတ် **General → Video**) ထဲမှာ:

| Setting | Value |
| --- | --- |
| Video Source | `MuJoCo Fake Cam` (attached USB camera) |
| USB Camera Format | `YUYV` / `YUY2` — sender နဲ့ တူရမယ် |
| Disabled When Disarmed ရှိလျှင် | ပိတ်ထားပါ — disarmed အချိန်မှာလည်း ကြည့်ရန် |
| UDP port / RTSP URL / GStreamer command | ထည့်စရာ မလိုပါ |

အရင် `UDP h.264 Video Stream` + port `5600` ကို ရွေးထားရင် ပြောင်းပါ။ လက်ရှိ sender က `:5600` ကို မပို့တော့လို့ အဲဒီ setting နဲ့ video မရောက်ပါဘူး။

### $\color{cyan}{\text{လုပ်နည်း}}$

1. QGC ကို ဖွင့်ထားရင် ပိတ်ပါ (သို့မဟုတ် settings ပြောင်းပြီး QGC ကို restart လုပ်ပါ)။
2. `sudo modprobe ...` လုပ်ပြီး `/dev/video9` ပေါ်နေကြောင်း စစ်ပါ။
3. QGC ကို ပြန်ဖွင့်ပြီး Video Source ထဲက `MuJoCo Fake Cam` ကို ရွေးပါ။
4. Fly View ကို ဖွင့်ပြီး video tile ကို ကြည့်ပါ။

**`test_trials` က QGC video source ကို ကိုယ်စား မပြောင်းပေးပါဘူး** — PX4/QGC MAVLink ချိတ်ဆက်မှုကိုပဲ စစ်တယ်။ ဒါကြောင့် ဒီ setting ကို တစ်ကြိမ် ကိုယ်တိုင်ပြောင်းထားရပါတယ်။

### $\color{cyan}{\text{မပေါ်ရင် စစ်ရမယ့်အရာ}}$

| လက္ခဏာ | စစ်နည်း / ပြင်နည်း |
| --- | --- |
| Dropdown ထဲမှာ `MuJoCo Fake Cam` မပါ | `v4l2-ctl --list-devices` နဲ့ `/dev/video9` ရှိမရှိစစ်ပါ။ Module မပါရင် Q12 အတိုင်း load လုပ်ပြီး QGC ကို restart လုပ်ပါ။ User က `video` group ထဲပါမရင် `sudo usermod -aG video $USER` ပြီး login ပြန်ဝင်ပါ။ |
| ကင်မရာပေါ်ပေမယ့် မည်း/အစိမ်း frame | Format ကို `YUY2` သို့မဟုတ် `YUYV` သို့ ပြောင်းပါ။ `exclusive_caps=1` နဲ့ module load ထားကြောင်း စစ်ပါ။ |
| Sender log မှာ `Upward video → /dev/video9 (v4l2loopback)` ပါပေမယ့် QGC မှာ မမြင်ရ | QGC က သီးခြား process ဖြစ်လို့ setting ကို ပြန်စစ်ပါ — ဟောင်းနေရင် UDP `5600` ကို ရှာနေတုန်း ဖြစ်နိုင်တယ်။ |
| Reboot ပြီးနောက် ပျောက်သွား | Boot တိုင်း module ပြန်လုပ်ရတာမို့ Q12/Q13 အတိုင်း ပြန်စစ်ပါ။ |

QGC အတွင်း decoded frame ကို နောင်မှ detector ချိတ်ချင်ရင် Q8 အတိုင်း `QVideoSink` ကနေ ယူပါ — ဒီ Q13 က video source ရွေးတာပဲ ဖြစ်ပါတယ်။

ရင်းမြစ်များ: [04_upward_camera_stream.md](./04_upward_camera_stream.md), [QGC Video settings](https://docs.qgroundcontrol.com/master/en/qgc-user-guide/settings_view/video.html), [GStreamer v4l2sink](https://gstreamer.freedesktop.org/documentation/video4linux2/v4l2sink.html)။
