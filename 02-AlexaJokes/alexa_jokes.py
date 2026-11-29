import os
import random
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

from PIL import Image, ImageDraw, ImageFilter, ImageTk # needs pillow installed

JOKES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "randomJokes.txt") # jokes file sits next to this script

WINDOW_W = 460
WINDOW_H = 620
CARD_BOX = (40, 64, 420, 580) # main card edges
SCALE = 3 # draw bigger then shrink so edges aren't jagged

BG = "#0b0b0d" # main colours
CARD_TOP = "#c6b8fc"
CARD_BOTTOM = "#8d6ff1"
INK = "#0e0b16"
SOFT_INK = "#2f2550"

def loadJokes(path):
   jokes = []
   with open(path, "r", encoding="utf-8") as file:
      for line in file:
         line = line.strip()
         if not line or "?" not in line:
            continue
         setup, punchline = line.split("?", 1) # split on first '?' so setup keeps its question mark
         jokes.append((setup.strip() + "?", punchline.strip()))
   return jokes

def blend(colour_a, colour_b, t): # mix two hex colours based on t (0 to 1)
   a = [int(colour_a[i:i + 2], 16) for i in (1, 3, 5)]
   b = [int(colour_b[i:i + 2], 16) for i in (1, 3, 5)]
   return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(a, b))

def roundedMask(size, box, radius):
   mask = Image.new("L", size, 0)
   ImageDraw.Draw(mask).rounded_rectangle([v * SCALE for v in box], radius * SCALE, fill=255)
   return mask

def makeBackground(): # build dark backdrop, glow and card gradient
   size = (WINDOW_W * SCALE, WINDOW_H * SCALE)
   glow = Image.new("RGB", (WINDOW_W, WINDOW_H), BG)
   ImageDraw.Draw(glow).ellipse((-130, 100, 110, 400), fill="#2a2145")
   image = glow.filter(ImageFilter.GaussianBlur(60)).resize(size)
   left, top, right, bottom = CARD_BOX
   back = (left + 16, top - 18, right - 16, top + 80)
   image.paste(Image.new("RGB", size, "#7c68b8"), (0, 0), roundedMask(size, back, 26))
   card = Image.new("RGB", size, CARD_TOP)
   draw = ImageDraw.Draw(card)
   for y in range(size[1]):
      t = min(1, max(0, (y / SCALE - top) / (bottom - top)))
      draw.line([(0, y), (size[0], y)], fill=blend(CARD_TOP, CARD_BOTTOM, t))
   image.paste(card, (0, 0), roundedMask(size, CARD_BOX, 30))
   return image.resize((WINDOW_W, WINDOW_H), Image.LANCZOS)

class AlexaJokeApp:

   def __init__(self, root, jokes):
      self.root = root
      self.jokes = jokes
      self.current_joke = None
      self.count = 0
      self.punchline_ready = False
      self.jobs = {} # one fade timer per text item
      self.images = []
      self.root.title("Alexa Tell Me a Joke")
      self.root.resizable(False, False)
      x = (root.winfo_screenwidth() - WINDOW_W) // 2 # centre window on screen
      y = max(0, (root.winfo_screenheight() - WINDOW_H) // 2 - 30)
      self.root.geometry(f"{WINDOW_W}x{WINDOW_H}+{x}+{y}")
      self.canvas = tk.Canvas(root, width=WINDOW_W, height=WINDOW_H, bg=BG, highlightthickness=0)
      self.canvas.pack()
      families = set(tkfont.families(root))
      self.family = next((f for f in ("Inter", "Segoe UI", "Helvetica Neue") if f in families), "Helvetica")
      self.background = makeBackground()
      self.images.append(ImageTk.PhotoImage(self.background))
      self.canvas.create_image(0, 0, image=self.images[0], anchor="nw")
      self.number = self.text(62, 138, "00", 96)
      self.pill((290, 89, 396, 121), "Alexa")
      self.setup = self.text(230, 222, "Ask Alexa for a joke to get started", 20,
                             SOFT_INK, anchor="center", width=320, justify="center")
      self.punchline = self.text(230, 300, "", 19, anchor="center", style="bold",
                                 width=320, justify="center")
      self.button((64, 356, 226, 406), "Alexa tell me a Joke", self.tellJoke, "tell")
      self.punchline_label = self.button((234, 356, 396, 406), "Show Punchline", self.showPunchline, "show")
      self.canvas.itemconfig(self.punchline_label, fill="#6a5a9c") # dimmed until a joke is shown
      self.button((64, 416, 226, 466), "Next Joke", self.tellJoke, "next")
      self.button((234, 416, 396, 466), "Quit", self.root.destroy, "quit")
      self.text(66, 509, "Jokes", 44, style="bold")
      self.text(66, 548, "Alexa, tell me a joke", 16, SOFT_INK)

   def text(self, x, y, content, size, colour=INK, anchor="w", style="normal", **options):
      font = (self.family, -size, style) # negative size means pixels
      return self.canvas.create_text(x, y, text=content, font=font, fill=colour, anchor=anchor, **options)

   def shape(self, box, fill, outline=None): # crop card behind shape so transparency blends cleanly
      x0, y0, x1, y1 = box
      w, h = x1 - x0, y1 - y0
      big = self.background.crop(box).resize((w * SCALE, h * SCALE)).convert("RGBA")
      layer = Image.new("RGBA", big.size, (0, 0, 0, 0))
      ImageDraw.Draw(layer).rounded_rectangle(
         (0, 0, w * SCALE - 1, h * SCALE - 1), h * SCALE // 2, fill=fill, outline=outline, width=SCALE)
      big.alpha_composite(layer)
      image = ImageTk.PhotoImage(big.resize((w, h), Image.LANCZOS))
      self.images.append(image) # keep reference or tk garbage-collects the image
      return image

   def pill(self, box, label):
      self.canvas.create_image(box[0], box[1], anchor="nw",
                               image=self.shape(box, (30, 15, 70, 55), (30, 15, 70, 110)))
      self.text((box[0] + box[2]) // 2, (box[1] + box[3]) // 2, label, 14, anchor="center")

   def button(self, box, label, command, tag): # rounded button on canvas with hover state
      normal = self.shape(box, (30, 15, 70, 45))
      hover = self.shape(box, (30, 15, 70, 90))
      item = self.canvas.create_image(box[0], box[1], anchor="nw", image=normal, tags=tag)
      caption = self.text((box[0] + box[2]) // 2, (box[1] + box[3]) // 2, label, 13,
                          anchor="center", style="bold", tags=tag)
      self.canvas.tag_bind(tag, "<Enter>", lambda e: (self.canvas.itemconfig(item, image=hover),
                                                     self.canvas.config(cursor="hand2")))
      self.canvas.tag_bind(tag, "<Leave>", lambda e: (self.canvas.itemconfig(item, image=normal),
                                                     self.canvas.config(cursor="")))
      self.canvas.tag_bind(tag, "<ButtonRelease-1>", lambda e: command())
      return caption

   def fadeText(self, item, y, step=0): # blend text from card colour into ink
      behind = blend(CARD_TOP, CARD_BOTTOM, (y - CARD_BOX[1]) / (CARD_BOX[3] - CARD_BOX[1]))
      self.canvas.itemconfig(item, fill=blend(behind, INK, step / 10))
      if step < 10:
         self.jobs[item] = self.root.after(30, lambda: self.fadeText(item, y, step + 1))

   def stopFades(self): # cancel leftover fade timers on new joke
      for job in self.jobs.values():
         self.root.after_cancel(job)
      self.jobs = {}

   def tellJoke(self):
      choice = random.choice(self.jokes)
      while len(self.jokes) > 1 and choice == self.current_joke: # avoid repeating the same joke back-to-back
         choice = random.choice(self.jokes)
      self.current_joke = choice
      self.count += 1
      self.punchline_ready = True
      self.stopFades()
      self.canvas.itemconfig(self.number, text=f"{self.count:02d}")
      self.canvas.itemconfig(self.setup, text=choice[0])
      self.canvas.itemconfig(self.punchline, text="")
      self.canvas.itemconfig(self.punchline_label, fill=INK)
      self.fadeText(self.setup, 222)

   def showPunchline(self):
      if self.punchline_ready:
         self.punchline_ready = False
         self.canvas.itemconfig(self.punchline, text=self.current_joke[1])
         self.canvas.itemconfig(self.punchline_label, fill="#6a5a9c")
         self.fadeText(self.punchline, 300)

def main():
   try: # load jokes before opening main window
      jokes = loadJokes(JOKES_FILE)
   except FileNotFoundError:
      jokes = None
      message = f"Could not find:\n{JOKES_FILE}"
      title = "File not found"
   else:
      message = "randomJokes.txt contains no valid jokes."
      title = "No jokes"
   if not jokes: # bail out with popup if file is missing or empty
      root = tk.Tk()
      root.withdraw()
      messagebox.showerror(title, message)
      root.destroy()
      return
   root = tk.Tk()
   AlexaJokeApp(root, jokes)
   root.mainloop()

if __name__ == "__main__":
   main()