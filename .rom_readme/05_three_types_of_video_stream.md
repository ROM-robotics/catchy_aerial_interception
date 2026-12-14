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

**နည်းလမ်း (ဂ) ရဲ့ software ဖြင့် video encode လုပ်ပြီး network မှတစ်ဆင့် ပို့တဲ့ပုံစံကို သုံးထားပါတယ်။**
လက်ရှိ MuJoCo simulation မှာတော့ Companion Computer နဲ့ CSI/USB Camera အစား
simulation run နေတဲ့ computer နဲ့ MuJoCo ရဲ့ `upward` camera ကို သုံးထားပါတယ်။
Default အနေနဲ့ စက်တစ်လုံးတည်းရှိ localhost (`127.0.0.1`) ဆီ ပို့ပါတယ်။
Wi-Fi / 4G / Radio Link hardware ကို လက်ရှိ pipeline မှာ မသုံးထားပါ။

ပို့ဆောင်ပုံက **MuJoCo upward camera → RGB frames → GStreamer x264enc → H.264 → RTP/UDP** ဖြစ်ပါတယ်။
`rtph264pay` က H.264 ကို RTP packet များအဖြစ် ထုပ်ပိုးပြီး `multiudpsink` က
တစ်ကြိမ် encode လုပ်ထားတဲ့ stream ကို receiver နှစ်ခုဆီ ပို့ပါတယ်။

| လက်ခံသူ | Default လိပ်စာ | လက်ခံပုံ |
| --- | --- | --- |
| QGroundControl (QGC) | `127.0.0.1:5600` | Video Source ကို `UDP h.264 Video Stream` ရွေးပြီး UDP port `5600` သတ်မှတ်ပါတယ်။ |
| Python / OpenCV receiver | `127.0.0.1:5601` | GStreamer ဖြင့် decode လုပ်ပြီး `appsink` မှ BGR frame များရယူပါတယ်။ |

လက်ရှိ stream ကို `--video` ဖြင့် ဖွင့်ရပြီး default video settings က `640×480`၊
`30 FPS`၊ H.264 bitrate `2000 kbit/s` ဖြစ်ပါတယ်။
ဒီ implementation မှာ Analog VTX၊ Digital Air Unit / Ground Unit နဲ့ RTSP server မပါပါ။

Implementation ကို [video sender](../src/mujoco_4-1-2_px4_1-17_sim/rom_px4_mujoco_adapter/upward_video.py)၊
[launcher options](../src/mujoco_4-1-2_px4_1-17_sim/rom_px4_mujoco_adapter/sitl_transport.py) နဲ့
[Python receiver](../src/mujoco_4-1-2_px4_1-17_sim/tools/capture_upward_frames.py) မှာ စစ်ဆေးနိုင်ပါတယ်။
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

လက်ရှိ repo က localhost simulation stream ဖြစ်လို့ ပြင်ပ radio range ကို မစမ်းသပ်ထားပါ။
`--video-host` ပြောင်းရုံနဲ့ 4G Internet မှတစ်ဆင့် အလိုအလျောက် ကြည့်နိုင်မှာမဟုတ်ဘဲ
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

လက်ရှိ repo ရဲ့ နည်းလမ်း (ဂ) အတွက်တော့ **`UDP h.264 Video Stream` + port `5600`** ကို သုံးပါတယ်။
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

### $\color{cyan}{\text{Web မှာ ဥပမာပုံ ကြည့်ရန်}}$

- [SIYI HM30 — Air Unit နဲ့ Ground Unit ပုံများပါတဲ့ official package list](https://siyi.biz/en/product/image-digital-link/hm30/list/)။ HM30 Ground Unit က သီးခြား module ဖြစ်ပြီး QGC အတွက် laptop/ဖုန်း ချိတ်သုံးတဲ့ပုံစံကို လေ့လာနိုင်ပါတယ်။
- [Herelink — official overview နဲ့ hardware ပုံများ](https://docs.cubepilot.org/herelink/herelink-overview)။ ဒီစနစ်ရဲ့ Ground Unit က screen နဲ့ control sticks ပါတဲ့ handheld controller ဖြစ်ပြီး QGC app ပါပါတယ်။
- [Herelink Air Unit 1.1 ပုံကို တိုက်ရိုက်ကြည့်ရန်](https://3175993181-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F-LUhw7cdLeWVORgnTA3i%2Fuploads%2Ff7HnNoXgKmjhCO6jHwoi%2Fairunit%201.1.png?alt=media&token=563683fd-4344-45d8-a0b3-03fa4fa86314)။ ဒရုန်းပေါ်မှာ တပ်တဲ့ဘက် ဖြစ်ပါတယ်။
- [Herelink Ground Controller ပုံကို တိုက်ရိုက်ကြည့်ရန်](https://3175993181-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F-LUhw7cdLeWVORgnTA3i%2Fuploads%2F3EF8GnqKhgRXLd6IAYIl%2FHerelink%20Controller%20.png?alt=media&token=b0659efc-b724-4fda-9899-3510c9440545)။ မြေပြင်ဘက်က ကိုင်တွယ်သုံးတဲ့ဘက် ဖြစ်ပါတယ်။

Herelink ရဲ့ HDMI input၊ Air Unit 1.1 Ethernet interface နဲ့ QGC app ပါဝင်မှုကို အထက်ပါ official overview မှာ ဖော်ပြထားပါတယ်။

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
