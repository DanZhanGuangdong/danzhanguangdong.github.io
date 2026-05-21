import tkinter as tk
from tkinter import font, messagebox, filedialog
import random
import threading
import time
import os
import math

# 尝试导入摄像头库
try:
    import cv2
    CAMERA_SUPPORT = True
except ImportError:
    CAMERA_SUPPORT = False

from PIL import Image, ImageDraw, ImageFont, ImageTk

# 尝试导入语音相关库
try:
    import speech_recognition as sr
    import pyttsx3
    VOICE_SUPPORT = True
except ImportError:
    VOICE_SUPPORT = False

class MagicMirrorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("✨ 幻彩魔镜 v4.0 (拍照版) ✨")
        self.root.geometry("550x950")
        self.root.configure(bg="#FDFBF7") 

        # 视觉升级配色
        self.colors = {
            "main_red": "#FF2442",    
            "bg_cream": "#FDFBF7",    
            "text_dark": "#1A1A1A",   
            "text_gray": "#888888",   
            "accent_gold": "#D4A373", 
            "sparkle": "#FFD700"
        }

        self.voice_support = VOICE_SUPPORT
        if self.voice_support:
            try:
                self.engine = pyttsx3.init()
                self.engine.setProperty('rate', 165)
            except: self.voice_support = False

        self.pro_responses = [
            {"type": "反焦虑", "content": "别卷了，你的美貌已经在这个维度满级了，去别的星球试试吧。🚀", "score": "99%"},
            {"type": "人间清醒", "content": "这颜值，不去当带货主播可惜了，毕竟现在的观众就爱看这种‘真实’的。🤡", "score": "12%"},
            {"type": "高级感", "content": "你的五官很有‘电影感’，尤其是那种‘生活磨砺后的沧桑感’。🎬", "score": "88%"},
            {"type": "扎心", "content": "颜值打分：2.0。别难过，满分是10000。💔", "score": "0.01%"},
            {"type": "社交货币", "content": "你是那种‘即便在黑白照里也依然看不出是谁’的独特美。🌫️", "score": "50%"},
            {"type": "博主神评", "content": "建议把这张脸投喂给AI，AI可能会直接产生自我意识并拒绝服务。🤖", "score": "负无穷"},
            {"type": "治愈系", "content": "美！美到我差点当场碎掉！当然，也可能是因为我该换显示屏了。💎", "score": "100%"},
            {"type": "大实话", "content": "你和美女之间，只差了一个‘回炉重造’的距离。👼", "score": "5%"}
        ]

        # 状态变量
        self.is_listening = False
        self.current_data = None
        self.is_scanning = False
        self.cap = None
        self.current_photo = None  # PIL Image
        self.camera_on = False

        self.setup_ui()
        self.animate_sparkles()

    def setup_ui(self):
        # 顶部
        header = tk.Frame(self.root, bg=self.colors["bg_cream"], pady=15)
        header.pack(fill="x")
        tk.Label(header, text="✨ 幻彩魔镜 ✨", font=("Microsoft YaHei", 24, "bold"), bg=self.colors["bg_cream"], fg=self.colors["text_dark"]).pack()
        tk.Label(header, text="—  THE REAL YOU  —", font=("Arial", 9, "bold"), bg=self.colors["bg_cream"], fg=self.colors["accent_gold"]).pack()

        # 核心镜面/摄像头区
        self.mirror_frame = tk.Frame(self.root, bg=self.colors["bg_cream"])
        self.mirror_frame.pack(padx=20, pady=5, fill="both", expand=True)

        self.canvas = tk.Canvas(self.mirror_frame, width=450, height=450, bg=self.colors["bg_cream"], highlightthickness=0)
        self.canvas.pack(expand=True)
        
        # 绘制高级感镜框
        self.canvas.create_oval(25, 25, 425, 425, outline=self.colors["accent_gold"], width=4)
        self.mirror_bg = self.canvas.create_oval(35, 35, 415, 415, fill="white", outline="#F0F0F0")
        
        # 用于显示摄像头/照片的 Image 容器
        self.photo_on_canvas = self.canvas.create_image(225, 225, image=None, state="hidden")
        
        # 镜内文字
        self.mirror_text = self.canvas.create_text(
            225, 225, text="请开启摄像头\n或上传一张美照开启测评", 
            font=("Microsoft YaHei", 12), fill=self.colors["text_gray"],
            width=250, justify="center"
        )
        
        # 扫描线
        self.scan_line = self.canvas.create_line(40, 225, 410, 225, fill=self.colors["main_red"], width=3, state="hidden")

        # 拍照/上传按钮区
        photo_btn_frame = tk.Frame(self.root, bg=self.colors["bg_cream"])
        photo_btn_frame.pack(fill="x", pady=10)
        
        self.cam_btn = tk.Button(photo_btn_frame, text="📷 开启/关闭摄像头", command=self.toggle_camera, bg="white", fg=self.colors["text_dark"], relief="flat", bd=1, highlightthickness=1, highlightbackground="#DDD")
        self.cam_btn.pack(side="left", expand=True, padx=5, ipady=5)
        
        self.upload_btn = tk.Button(photo_btn_frame, text="📁 上传本地照片", command=self.upload_photo, bg="white", fg=self.colors["text_dark"], relief="flat", bd=1, highlightthickness=1, highlightbackground="#DDD")
        self.upload_btn.pack(side="left", expand=True, padx=5, ipady=5)

        # 交互区
        footer = tk.Frame(self.root, bg="white", padx=40, pady=20)
        footer.pack(fill="x", side="bottom")
        
        self.input_entry = tk.Entry(footer, font=("Microsoft YaHei", 11), bg="#F5F5F5", bd=0, justify="center")
        self.input_entry.pack(fill="x", ipady=8, pady=(0, 15))
        self.input_entry.insert(0, "魔镜魔镜，我是不是世界上最美的女人？")

        btn_box = tk.Frame(footer, bg="white")
        btn_box.pack(fill="x")

        self.ask_btn = tk.Button(btn_box, text="立即召唤魔镜", command=self.ask_mirror, font=("Microsoft YaHei", 12, "bold"), bg=self.colors["text_dark"], fg="white", relief="flat", cursor="hand2")
        self.ask_btn.pack(side="left", fill="x", expand=True, padx=(0, 5), ipady=12)

        self.voice_btn = tk.Button(btn_box, text="🎤 语音互动", command=self.start_voice_thread, font=("Microsoft YaHei", 12, "bold"), bg=self.colors["main_red"], fg="white", relief="flat", cursor="hand2")
        self.voice_btn.pack(side="left", fill="x", expand=True, padx=(5, 0), ipady=12)

        self.share_btn = tk.Button(footer, text="✦ 生成颜值测评报告 (带照片版) ✦", command=self.save_poster, font=("Microsoft YaHei", 10, "bold"), bg="white", fg=self.colors["accent_gold"], relief="flat", bd=1, highlightthickness=1, highlightbackground=self.colors["accent_gold"])
        self.share_btn.pack(fill="x", pady=(15, 0), ipady=8)

    def toggle_camera(self):
        if not CAMERA_SUPPORT:
            messagebox.showinfo("提示", "当前环境暂不支持摄像头功能，请直接使用‘上传本地照片’功能。")
            return

        if not self.camera_on:
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                messagebox.showerror("错误", "无法打开摄像头")
                return
            self.camera_on = True
            self.canvas.itemconfig(self.photo_on_canvas, state="normal")
            self.canvas.itemconfig(self.mirror_text, state="hidden")
            self.update_camera_frame()
        else:
            self.camera_on = False
            if self.cap:
                self.cap.release()
            self.canvas.itemconfig(self.photo_on_canvas, state="hidden")
            self.canvas.itemconfig(self.mirror_text, state="normal", text="请开启摄像头\n或上传一张美照开启测评")

    def update_camera_frame(self):
        if self.camera_on and self.cap:
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.flip(frame, 1)
                # 裁剪成正方形并缩放
                h, w, _ = frame.shape
                side = min(h, w)
                frame = frame[(h-side)//2:(h+side)//2, (w-side)//2:(w+side)//2]
                frame = cv2.resize(frame, (380, 380))
                
                # 转换给 Tkinter 使用
                cv2_im = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                self.current_photo = Image.fromarray(cv2_im)
                
                # 创建圆形遮罩
                mask = Image.new('L', (380, 380), 0)
                draw = ImageDraw.Draw(mask)
                draw.ellipse((0, 0, 380, 380), fill=255)
                self.current_photo.putalpha(mask)
                
                self.tk_photo = ImageTk.PhotoImage(self.current_photo)
                self.canvas.itemconfig(self.photo_on_canvas, image=self.tk_photo)
            self.root.after(20, self.update_camera_frame)

    def upload_photo(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.jpg *.jpeg *.png")])
        if file_path:
            self.camera_on = False
            if self.cap: self.cap.release()
            
            img = Image.open(file_path)
            # 裁剪并缩放
            w, h = img.size
            side = min(w, h)
            img = img.crop(((w-side)//2, (h-side)//2, (w+side)//2, (h+side)//2))
            img = img.resize((380, 380))
            
            # 圆形遮罩
            mask = Image.new('L', (380, 380), 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0, 380, 380), fill=255)
            img.putalpha(mask)
            
            self.current_photo = img
            self.tk_photo = ImageTk.PhotoImage(img)
            self.canvas.itemconfig(self.photo_on_canvas, image=self.tk_photo, state="normal")
            self.canvas.itemconfig(self.mirror_text, state="hidden")

    def animate_sparkles(self):
        if not self.is_scanning:
            x, y = random.randint(10, 500), random.randint(10, 500)
            s = self.canvas.create_text(x, y, text="✧", fill=self.colors["sparkle"], font=("Arial", random.randint(8, 14)))
            self.root.after(600, lambda: self.canvas.delete(s))
        self.root.after(400, self.animate_sparkles)

    def ask_mirror(self):
        if not self.current_photo and not self.camera_on:
            messagebox.showwarning("提示", "请先拍照或上传一张照片，否则魔镜看不见你哦！")
            return
        
        user_input = self.input_entry.get().strip()
        if "最美" in user_input or "美" in user_input:
            self.start_scanning_animation()
        else:
            self.canvas.itemconfig(self.mirror_text, state="normal", text="我只回答关于‘美’的问题。🔮")

    def start_scanning_animation(self):
        if self.is_scanning: return
        self.is_scanning = True
        self.camera_on = False # 锁定画面进行扫描
        self.canvas.itemconfig(self.scan_line, state="normal")
        
        def animate_line(y):
            if y > 410 or not self.is_scanning:
                self.canvas.itemconfig(self.scan_line, state="hidden")
                self.finalize_response()
                return
            self.canvas.coords(self.scan_line, 40, y, 410, y)
            self.root.after(20, lambda: animate_line(y + 6))
        animate_line(40)

    def finalize_response(self):
        data = random.choice(self.pro_responses)
        self.current_data = data
        self.canvas.itemconfig(self.mirror_text, state="normal", text=f"【{data['type']}】\n\n{data['content']}\n\n颜值分：{data['score']}", font=("Microsoft YaHei", 12, "bold"), fill="white")
        # 为文字增加半透明背景框，方便阅读
        self.is_scanning = False
        if self.voice_support:
            threading.Thread(target=lambda: self.speak(data['content'])).start()

    def speak(self, text):
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except: pass

    def save_poster(self):
        if not self.current_data or not self.current_photo:
            messagebox.showwarning("提示", "请先拍照测评后再生成报告！")
            return

        try:
            w, h = 1200, 1800
            poster = Image.new('RGB', (w, h), color=self.colors["bg_cream"])
            draw = ImageDraw.Draw(poster)
            
            # 装饰边框
            draw.rectangle([40, 40, 1160, 1760], outline=self.colors["accent_gold"], width=8)

            try:
                font_path = "C:/Windows/Fonts/msyhbd.ttc"
                font_title = ImageFont.truetype(font_path, 110)
                font_main = ImageFont.truetype(font_path, 65)
                font_tag = ImageFont.truetype(font_path, 45)
            except: font_title = font_main = font_tag = ImageFont.load_default()

            draw.text((w/2, 200), "✨ 幻彩魔镜测评报告 ✨", font=font_title, fill=self.colors["text_dark"], anchor="mm")

            # 合成用户照片
            user_img = self.current_photo.convert("RGBA").resize((600, 600))
            poster.paste(user_img, (300, 350), user_img)
            draw.ellipse([300, 350, 900, 950], outline=self.colors["accent_gold"], width=15)

            # 内容
            content = self.current_data['content']
            lines = [content[i:i+12] for i in range(0, len(content), 12)]
            y = 1100
            for line in lines:
                draw.text((w/2, y), line, font=font_main, fill=self.colors["text_dark"], anchor="mm")
                y += 100

            draw.text((w/2, 1450), f"颜值真实度得分：{self.current_data['score']}", font=font_main, fill=self.colors["main_red"], anchor="mm")
            draw.text((w/2, 1650), "#魔镜测评 #真实颜值 #小红书爆款", font=font_tag, fill=self.colors["text_gray"], anchor="mm")

            file_name = f"Magic_Mirror_Report_{int(time.time())}.png"
            poster.save(file_name)
            messagebox.showinfo("成功", f"报告已保存：{file_name}\n已自动打开文件夹。")
            os.startfile(".")
        except Exception as e:
            messagebox.showerror("失败", str(e))

    def start_voice_thread(self):
        if not self.voice_support: return
        if self.is_listening: return
        self.is_listening = True
        self.voice_btn.config(text="倾听中...", bg="#666666")
        threading.Thread(target=self.listen_voice).start()

    def listen_voice(self):
        r = sr.Recognizer()
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=0.5)
            try:
                audio = r.listen(source, timeout=5, phrase_time_limit=5)
                text = r.recognize_google(audio, language='zh-CN')
                self.root.after(0, lambda: self.handle_voice_input(text))
            except: pass
            finally:
                self.is_listening = False
                self.root.after(0, lambda: self.voice_btn.config(text="🎤 语音互动", bg=self.colors["main_red"]))

    def handle_voice_input(self, text):
        self.input_entry.delete(0, tk.END)
        self.input_entry.insert(0, text)
        if "美" in text: self.ask_mirror()

if __name__ == "__main__":
    root = tk.Tk()
    app = MagicMirrorApp(root)
    root.mainloop()
