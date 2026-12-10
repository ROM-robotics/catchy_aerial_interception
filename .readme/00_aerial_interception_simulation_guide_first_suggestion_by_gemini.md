# $\color{#00c853}{\text{ဝေဟင်ကြားဖြတ်ဖမ်းယူမှု စမ်းသပ်ပလက်ဖောင်း လမ်းညွှန်}}$

ဤလမ်းညွှန်တွင် **MuJoCo**, **PX4 SITL** နှင့် **ROS 2** ကို ပေါင်းစပ်ကာ ကြိုး သို့မဟုတ် ပိုက်ဖြင့် ဖမ်းယူမှု၊ ဖမ်းယူပြီးနောက် ဝန်တိုးလာမှု၊ ကြိုးတင်းလာမှုနှင့် တွဲလောင်းဝန် လွှဲယမ်းမှုတို့ကို simulation ဖြင့် စမ်းသပ်မည့် ပလက်ဖောင်းတည်ဆောက်ပုံကို ဖော်ပြထားသည်။

## $\color{red}{\text{စနစ်တည်ဆောက်ပုံ}}$

စနစ်ကို အောက်ပါအပိုင်းများအဖြစ် ခွဲထားပါ။ နောက်ပိုင်း hardware သို့ ပြောင်းသုံးနိုင်ရန် interface များကို သီးခြားထားပါ။

* **MuJoCo:** Drone၊ rotor၊ ကြိုး၊ payload နှင့် ထိတွေ့မှုတို့၏ ရုပ်ပိုင်းဆိုင်ရာ လှုပ်ရှားမှုကို တွက်ချက်သည်။
* **PX4 SITL:** Sensor အချက်အလက်များမှ အခြေအနေကို ခန့်မှန်းပြီး attitude၊ position နှင့် velocity control ကို လုပ်ဆောင်သည်။
* **ROS 2:** Target tracking၊ guidance၊ ဖမ်းယူမှုအခြေအနေစီမံခန့်ခွဲမှုနှင့် telemetry ကို ဆောင်ရွက်သည်။ PX4 ချိတ်ဆက်မှုအတွက် uXRCE-DDS သို့မဟုတ် MAVROS ကို အသုံးပြုနိုင်သည်။
* **ဖမ်းယူမှုနှင့် payload:** Catch mechanism၊ ကြိုးနှင့် ဖမ်းယူပြီးနောက် တိုးလာသော mass/inertia ကို MuJoCo model ထဲတွင် ထည့်သွင်းသည်။

```mermaid
flowchart TB
    ros["ROS 2<br/>Target tracking၊ guidance၊ telemetry"]
    px4["PX4 SITL<br/>State estimation နှင့် flight control"]
    mujoco["MuJoCo<br/>Drone၊ rotor၊ ကြိုးနှင့် payload physics"]

    ros -->|"uXRCE-DDS သို့မဟုတ် MAVROS"| px4
    px4 -->|"Motor/actuator commands"| mujoco
    mujoco -->|"IMU နှင့် simulation state"| px4

    classDef middleware fill:#d9ead3,stroke:#38761d,color:#000
    classDef controller fill:#cfe2f3,stroke:#1155cc,color:#000
    classDef physics fill:#eeeeee,stroke:#666666,color:#000
    class ros middleware
    class px4 controller
    class mujoco physics
```

## $\color{red}{\text{MJCF မော်ဒယ်နှင့် ဖမ်းယူမှု ရူပဗေဒ}}$

### $\color{cyan}{\text{Drone နှင့် rotor}}$

* Frame ၏ mass၊ inertia tensor နှင့် rotor တပ်ဆင်ရာ အကွာအဝေးတို့ကို သတ်မှတ်ပါ။
* Rotor တစ်ခုစီ၏ thrust နှင့် reaction torque ကို actuator model နှင့် MuJoCo `ctrl` တန်ဖိုးများသို့ မှန်ကန်စွာ ချိတ်ဆက်ပါ။

### $\color{cyan}{\text{ကြိုးနှင့် တွဲလောင်းဝန်}}$

* တင်းနေသောကြိုးကို ခန့်မှန်းရန် spatial `tendon` ကို အသုံးပြုနိုင်သည်။ ကြိုးလျော့ခြင်းနှင့် ပြန်တင်းခြင်းကိုပါ ကိုယ်စားပြုရမည်ဆိုလျှင် articulated chain သို့မဟုတ် သင့်လျော်သော unilateral constraint ကို စမ်းသပ်အသုံးပြုပါ။
* Payload (ဥပမာ $1\text{ kg}$) အတွက် သီးခြား body နှင့် mass/inertia ကို သတ်မှတ်ပြီး ဖမ်းယူမှု contact သို့မဟုတ် constraint ကို model ထဲတွင် ထည့်ပါ။
* Contact နှင့် constraint ၏ `solref`, `solimp` ကို ချိန်ညှိပါ။ Timestep၊ solver နှင့် ကြိုး၏တင်းအားပြောင်းလဲမှုတို့အောက်တွင် simulation တည်ငြိမ်မှုရှိကြောင်း စမ်းသပ်ပါ။

### $\color{cyan}{\text{ဖမ်းယူချိန် အားလွှဲပြောင်းမှု}}$

* ဖမ်းယူမှုတွင် momentum ပြောင်းလဲမှုကြောင့် drone attitude၊ အမြင့်နှင့် payload လွှဲယမ်းမှု မည်သို့ပြောင်းလဲသည်ကို တိုင်းတာပါ။
* Actuator limit နှင့် controller gain များကို ချိန်ညှိပြီး saturation ဖြစ်မှုနှင့် oscillation တို့ကို စောင့်ကြည့်ပါ။

## $\color{red}{\text{PX4 SITL နှင့် ROS 2 ချိတ်ဆက်မှု}}$

1. MuJoCo မှ position၊ velocity၊ attitude နှင့် IMU gyro/accelerometer အချက်အလက်များကို PX4 SITL သို့ ပို့ပါ။
2. PX4 မှ motor/actuator command များကို MuJoCo rotor model သို့ ပြန်ပို့ပါ။
3. Simulation clock၊ coordinate frame၊ message update rate နှင့် latency တို့ကို ညှိပါ။
4. ROS 2 တွင် target tracking၊ catch timing နှင့် `Approach` → `Intercept` → `Post-Catch Stabilization` အဆင့်များကို စီမံပါ။
5. PX4 parameter နှင့် guidance interface များကို simulation-specific code မှ ခွဲထားပြီး real hardware အတွက် ပြန်သုံးနိုင်အောင် ဒီဇိုင်းဆွဲပါ။

## $\color{red}{\text{စတင်စမ်းသပ်ရန် အဆင့်များ}}$

1. MuJoCo ထဲတွင် quadrotor model ကို တည်ဆောက်ပြီး hover နှင့် position/velocity tracking တည်ငြိမ်အောင် ပြုလုပ်ပါ။
2. PX4 SITL နှင့် ROS 2 ချိတ်ဆက်ပြီး sensor နှင့် actuator loop၊ latency နှင့် update rate တို့ကို စစ်ဆေးပါ။
3. ကြိုးနှင့် payload ကို တဖြည်းဖြည်းထည့်ပြီး catch event မတိုင်မီ၊ ဖြစ်နေစဉ်နှင့် ဖြစ်ပြီးနောက် တုံ့ပြန်မှုကို မှတ်တမ်းတင်ပါ။
4. ချဉ်းကပ်အမြန်နှုန်း၊ ဖမ်းယူမှုအကွာအဝေးနှင့် swing angle မတူညီစွာ ထပ်ခါတလဲလဲ စမ်းသပ်ကာ controller တည်ငြိမ်မှုနှင့် actuator saturation ကို အကဲဖြတ်ပါ။
