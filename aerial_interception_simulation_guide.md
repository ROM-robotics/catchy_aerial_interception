# Aerial Interception Simulation Platform (MuJoCo + PX4 SITL + ROS 2)

ပုံထဲက **CATCHY Robotics** ရဲ့ Counter-UAS / Aerial Interception စနစ်လိုမျိုး **MuJoCo + PX4 SITL + ROS 2** ပေါင်းစပ်ပြီး ကြိုး/ပိုက်နဲ့ ဖမ်းယူခြင်း (tethered/net interception)၊ ဖမ်းယူလိုက်ချိန် ကြိုးတင်းသွားမှု (strings snap taut)၊ target လွှဲယမ်းမှု (pendulum swing) နဲ့ အပိုဝန် (ဥပမာ $1\text{ kg}$ payload) ချိတ်ဆွဲမိချိန် drone frame နဲ့ flight controller ရဲ့ တုံ့ပြန်ပုံတွေကို စမ်းသပ်နိုင်မယ့် simulation platform တည်ဆောက်ပုံ လမ်းညွှန်ဖြစ်ပါတယ်။

---

## ၁။ System Architecture (အလုပ်လုပ်ပုံ ဗိသုကာ)

စနစ်တစ်ခုလုံးကို Real hardware ဆီ ပြန်ပြောင်းသုံးနိုင်အောင် (Sim-to-Real) အောက်ပါအတိုင်း အပိုင်း (၄) ပိုင်းခွဲပြီး တည်ဆောက်သင့်ပါတယ်—

* **Physics Engine (MuJoCo):** Multi-body dynamics၊ cable/tendon/string constraints၊ pendulum swing နဲ့ contact/impulse forces တွေကို step-by-step တွက်ချက်ပေးမယ့် အပိုင်းပါ။
* **Flight Controller (PX4 SITL):** Sensor/state interface နဲ့ attitude/position/velocity control loop တွေကို run မယ့် အပိုင်းပါ။
* **Middleware & High-Level Logic (ROS 2):** Perception/target tracking၊ guidance/catch state machine၊ telemetry နဲ့ PX4 bridge (ဥပမာ uXRCE-DDS / MAVROS) ချိတ်ဆက်မယ့် အပိုင်းပါ။
* **Payload / Tether & Catch Dynamics:** ကြိုး (strings/tethers)၊ catch mechanism နဲ့ ဖမ်းပြီးနောက်ပိုင်း ထပ်တိုးလာတဲ့ mass/inertia နဲ့ swing disturbances တွေကို MJCF model ထဲမှာ ထည့်သွင်းတည်ဆောက်ရပါမယ်။

```text
+-------------------------------------------------------------------+
|                        ROS 2 (High-Level)                         |
|  - Target Tracking / Perception                                   |
|  - Guidance & Interception State Machine                          |
|  - Telemetry, Logging & Parameter Tuning                          |
+---------------------------------+---------------------------------+
                                  | uXRCE-DDS / MAVROS
                                  v
+-------------------------------------------------------------------+
|                        PX4 SITL (Autopilot)                       |
|  - State Estimation (EKF2)                                        |
|  - Position / Velocity / Attitude / Rate Controllers              |
+---------------------------------+---------------------------------+
                                  | Motor/Actuator Commands & Sensor Data
                                  v
+-------------------------------------------------------------------+
|                     MuJoCo (Physics Simulation)                   |
|  - Drone Rigid Body & Rotor Thrust/Torque                         |
|  - Tethers / Strings (Tendons / Articulated Chains)               |
|  - Target Interception Impulse & Post-Catch Pendulum Load (~1 kg) |
+-------------------------------------------------------------------+
```

---

## ၂။ MJCF Model & Catch Physics တည်ဆောက်ခြင်း

### Drone Frame & Rotors
* Drone frame ရဲ့ mass၊ inertia tensor နဲ့ rotor arm geometry တွေကို တိကျစွာ သတ်မှတ်ပါ။
* Propellers/actuators တွေရဲ့ thrust နဲ့ reaction torque တွေကို MuJoCo control inputs (`ctrl`) အဖြစ် map လုပ်ပါ။

### Strings / Pendulum / Added Mass
* ကြိုးအတွက် MuJoCo ရဲ့ `tendon` (spatial tendon) သို့မဟုတ် အဆစ်ငယ်လေးတွေ ဆက်ထားတဲ့ articulated chain (`ball`/`hinge` joints) တွေကို အသုံးပြုပြီး target သို့မဟုတ် payload (ဥပမာ $\approx 1\text{ kg}$) ချိတ်ဆွဲထားတဲ့ model ဖန်တီးပါ။
* ကြိုးတင်းသွားချိန် (snap taut) မှာ simulation မပျက်စီးစေဖို့ stiffness နဲ့ damping parameters (`solref`, `solimp`) တွေကို သေချာချိန်ညှိပါ။

### Impulse & Disturbance Handling
* Interception ဖြစ်တဲ့အခါ sudden momentum transfer နဲ့ center-of-mass / pendulum oscillation ကြောင့် controller saturate မဖြစ်အောင် actuator limits နဲ့ control gains တွေကို စမ်းသပ်ညှိယူပါ။

---

## ၃။ MuJoCo ↔ PX4 SITL ↔ ROS 2 ချိတ်ဆက်မှု Workflow

1. **State & Sensor Bridge:** MuJoCo ရဲ့ simulation state (position, velocity, quaternion/attitude, IMU gyro/accelerometer readings) ကို PX4 SITL ဘက်သို့ ပို့ပေးပါ။
2. **Control Command Loop:** PX4 SITL က ထွက်လာတဲ့ motor/actuator commands တွေကို MuJoCo ရဲ့ rotor thrust/torque models တွေဆီ ပြန်ထည့်ပါ။
3. **ROS 2 Integration:** Target detection/tracking၊ catch timing၊ guidance mode ပြောင်းလဲမှု (`Approach` $\rightarrow$ `Intercept` $\rightarrow$ `Post-Catch Stabilization`) နဲ့ logging/monitoring တွေကို ROS 2 nodes တွေကနေ ထိန်းချုပ်ပါ။
4. **Sim-to-Real Readiness:** PX4 parameter sets နဲ့ offboard/guidance interfaces တွေကို real flight controller မှာပါ ပြန်သုံးနိုင်အောင် modular ခွဲထားပါ။

---

## ၄။ အဆင့်လိုက် စတင်ရန် လမ်းညွှန် (Step-by-Step)

1. **Base Drone in MuJoCo:** ပုံမှန် quadrotor/multirotor model တစ်ခုကို MuJoCo ထဲမှာ stable hover နဲ့ velocity/position tracking အရင်ရအောင် ညှိပါ။
2. **PX4 + ROS 2 Loop:** PX4 SITL နဲ့ ROS 2 ကြား topic/command latency နဲ့ update rate တွေကို စစ်ဆေးပြီး clean control loop တစ်ခု တည်ဆောက်ပါ။
3. **Add Catch / Tether / Mass Shift:** ကြိုး သို့မဟုတ် hanging mass (ဥပမာ $1\text{ kg}$ payload) ကို model ထဲထည့်ပြီး catch event ဖြစ်ချိန်မှာ attitude/altitude ဘယ်လောက် ထိုးကျ/ယိမ်းယိုင်သွားလဲ တိုင်းတာပါ။
4. **Tune & Stress-Test:** Target approach speed၊ catch offset နဲ့ swing angles အမျိုးမျိုးနဲ့ repeated runs လုပ်ပြီး controller robust ဖြစ်မဖြစ် စစ်ဆေးပါ။