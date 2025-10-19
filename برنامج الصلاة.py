from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line
from kivy.uix.widget import Widget
from kivy.core.window import Window
import math
import random
from datetime import date
from praytimes import PrayTimes
from geopy.geocoders import Nominatim
from plyer import gps, compass  # للوصول إلى GPS والبوصلة

# دالة حساب اتجاه القبلة (كما في السابق)
def calculate_qibla_direction(lat, lon):
    kaaba_lat = 21.4225
    kaaba_lon = 39.8262
    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)
    kaaba_lat_rad = math.radians(kaaba_lat)
    kaaba_lon_rad = math.radians(kaaba_lon)
    delta_lon = kaaba_lon_rad - lon_rad
    y = math.sin(delta_lon) * math.cos(kaaba_lat_rad)
    x = math.cos(lat_rad) * math.sin(kaaba_lat_rad) - math.sin(lat_rad) * math.cos(kaaba_lat_rad) * math.cos(delta_lon)
    qibla_angle = math.atan2(y, x)
    qibla_angle_deg = math.degrees(qibla_angle)
    if qibla_angle_deg < 0:
        qibla_angle_deg += 360
    return qibla_angle_deg

# قائمة الأذكار
dhikr_list = [
    "سبحان الله", "الحمد لله", "لا إله إلا الله", "الله أكبر",
    "صلى الله عليه وسلم", "استغفر الله", "لا حول ولا قوة إلا بالله",
    "اللهم صل على محمد وعلى آل محمد"
]

# واجهة البوصلة (رسم بسيط)
class CompassWidget(Widget):
    def __init__(self, qibla_angle=0, **kwargs):
        super().__init__(**kwargs)
        self.qibla_angle = qibla_angle
        self.bind(size=self.update_canvas, pos=self.update_canvas)

    def update_canvas(self, *args):
        self.canvas.clear()
        with self.canvas:
            # دائرة البوصلة
            Color(0, 0, 1)  # أزرق
            Ellipse(pos=self.pos, size=self.size)
            # اتجاهات أساسية
            center_x, center_y = self.center
            radius = min(self.width, self.height) / 2
            Color(1, 1, 1)  # أبيض
            Line(points=[center_x, center_y, center_x, center_y + radius], width=2)  # شمال
            Line(points=[center_x, center_y, center_x + radius, center_y], width=2)  # شرق
            Line(points=[center_x, center_y, center_x, center_y - radius], width=2)  # جنوب
            Line(points=[center_x, center_y, center_x - radius, center_y], width=2)  # غرب
            # اتجاه القبلة (أحمر)
            Color(1, 0, 0)
            angle_rad = math.radians(self.qibla_angle)
            end_x = center_x + radius * math.sin(angle_rad)
            end_y = center_y + radius * math.cos(angle_rad)
            Line(points=[center_x, center_y, end_x, end_y], width=4)

# الواجهة الرئيسية
class PrayerApp(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation='vertical', **kwargs)
        self.latitude = None
        self.longitude = None
        self.qibla_angle = 0

        # عناصر الواجهة
        self.add_widget(Label(text="تطبيق أوقات الصلاة والقبلة", font_size=20))
        
        # تحديد الموقع
        self.location_label = Label(text="الموقع: غير محدد")
        self.add_widget(self.location_label)
        self.gps_button = Button(text="تحديد الموقع عبر GPS")
        self.gps_button.bind(on_press=self.get_gps_location)
        self.add_widget(self.gps_button)
        
        # إدخال يدوي
        self.lat_input = TextInput(hint_text="خط العرض", multiline=False)
        self.lon_input = TextInput(hint_text="خط الطول", multiline=False)
        self.manual_button = Button(text="تحديد يدوي")
        self.manual_button.bind(on_press=self.set_manual_location)
        self.add_widget(self.lat_input)
        self.add_widget(self.lon_input)
        self.add_widget(self.manual_button)
        
        # عرض أوقات الصلاة
        self.prayer_label = Label(text="أوقات الصلاة: اضغط على تحديد الموقع أولاً")
        self.add_widget(self.prayer_label)
        
        # البوصلة
        self.compass = CompassWidget()
        self.add_widget(self.compass)
        self.compass_button = Button(text="عرض اتجاه القبلة")
        self.compass_button.bind(on_press=self.show_qibla)
        self.add_widget(self.compass_button)
        
        # الأذكار
        self.dhikr_label = Label(text="ذكر: اضغط لعرض")
        self.add_widget(self.dhikr_label)
        self.dhikr_button = Button(text="عرض ذكر عشوائي")
        self.dhikr_button.bind(on_press=self.show_dhikr)
        self.add_widget(self.dhikr_button)
        
        # تذكير دوري بالأذكار
        Clock.schedule_interval(self.show_dhikr, 600)  # كل 10 دقائق

    def get_gps_location(self, instance):
        try:
            gps.configure(on_location=self.on_location)
            gps.start()
        except Exception as e:
            self.location_label.text = f"خطأ في GPS: {str(e)}"

    def on_location(self, **kwargs):
        self.latitude = kwargs['lat']
        self.longitude = kwargs['lon']
        self.location_label.text = f"الموقع: {self.latitude}, {self.longitude}"
        self.update_prayer_times()
        gps.stop()

    def set_manual_location(self, instance):
        try:
            self.latitude = float(self.lat_input.text)
            self.longitude = float(self.lon_input.text)
            self.location_label.text = f"الموقع اليدوي: {self.latitude}, {self.longitude}"
            self.update_prayer_times()
        except ValueError:
            popup = Popup(title="خطأ", content=Label(text="أدخل أرقام صحيحة"), size_hint=(0.6, 0.4))
            popup.open()

    def update_prayer_times(self):
        if self.latitude and self.longitude:
            pt = PrayTimes()
            pt.setMethod('ISNA')
            today = date.today()
            times = pt.getTimes(today, (self.latitude, self.longitude), 2)
            self.prayer_label.text = f"الفجر: {times['fajr']}\nالشروق: {times['sunrise']}\nالظهر: {times['dhuhr']}\nالعصر: {times['asr']}\nالمغرب: {times['maghrib']}\nالعشاء: {times['isha']}"
            self.qibla_angle = calculate_qibla_direction(self.latitude, self.longitude)

    def show_qibla(self, instance):
        if self.qibla_angle:
            self.compass.qibla_angle = self.qibla_angle
            self.compass.update_canvas()
            popup = Popup(title="اتجاه القبلة", content=Label(text=f"الزاوية: {self.qibla_angle:.2f} درجة"), size_hint=(0.6, 0.4))
            popup.open()
        else:
            popup = Popup(title="خطأ", content=Label(text="حدد الموقع أولاً"), size_hint=(0.6, 0.4))
            popup.open()

    def show_dhikr(self, dt=None):
        dhikr = random.choice(dhikr_list)
        self.dhikr_label.text = f"ذكر: {dhikr}"
        if "صلى الله عليه وسلم" in dhikr or "محمد" in dhikr:
            self.dhikr_label.text += "\nتذكير: صلى الله عليه وسلم"

class PrayerTimesApp(App):
    def build(self):
        return PrayerApp()

if __name__ == "__main__":
    PrayerTimesApp().run()
