import random
import tkinter as tk
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageFilter, ImageTk # needs pillow installed

TOTAL_QUESTIONS = 10 # quiz length, points and pause between questions
POINTS_FIRST_ATTEMPT = 10
POINTS_SECOND_ATTEMPT = 5
FEEDBACK_DELAY_MS = 1300

DIFFICULTY_RANGES = { # number ranges per difficulty
   "Easy": (0, 9),
   "Moderate": (10, 99),
   "Advanced": (1000, 9999),
}

DIFFICULTY_DESCRIPTIONS = {
   "Easy": "single digit numbers",
   "Moderate": "double digit numbers",
   "Advanced": "4 digit numbers",
}

WINDOW_W = 460
WINDOW_H = 620
CARD_BOX = (40, 64, 420, 580) # main card edges
SCALE = 3 # draw bigger then shrink so edges aren't jagged

BG = "#0b0b0d" # main colours
CARD_TOP = "#c6b8fc"
CARD_BOTTOM = "#8d6ff1"
FIELD = "#dcd3fe"
INK = "#0e0b16"
SOFT_INK = "#2f2550"
GREEN = "#0b4a2a"
RED = "#7a0c24"
CONFETTI_COLOURS = ["#ffd75e", "#ffffff", "#2f2550", "#7ed99b", "#f7768e"]

def randomInt(difficulty):
   low, high = DIFFICULTY_RANGES[difficulty]
   return random.randint(low, high)

def decideOperation():
   return random.choice(["+", "-"])

def gradeFor(score):
   for minimum, grade in ((90, "A+"), (80, "A"), (70, "B"), (60, "C"), (50, "D")):
      if score >= minimum:
         return grade
   return "F"

def rgb(colour):
   return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))

def blend(colour_a, colour_b, t): # mix two hex colours based on t (0 to 1)
   mixed = [int(a + (b - a) * t) for a, b in zip(rgb(colour_a), rgb(colour_b))]
   return "#%02x%02x%02x" % tuple(mixed)

def scaled(box):
   return [v * SCALE for v in box]

def roundedMask(size, box, radius):
   mask = Image.new("L", size, 0)
   ImageDraw.Draw(mask).rounded_rectangle(scaled(box), radius * SCALE, fill=255)
   return mask

def gradient(size, top, bottom, y0, y1):
   image = Image.new("RGB", size, top)
   draw = ImageDraw.Draw(image)
   for y in range(size[1]):
      t = min(1, max(0, (y / SCALE - y0) / (y1 - y0)))
      draw.line([(0, y), (size[0], y)], fill=blend(top, bottom, t))
   return image

def makeBackground(): # build the dark backdrop, glow and card gradient
   size = (WINDOW_W * SCALE, WINDOW_H * SCALE)
   glow = Image.new("RGB", (WINDOW_W, WINDOW_H), BG)
   ImageDraw.Draw(glow).ellipse((-130, 100, 110, 400), fill="#2a2145")
   image = glow.filter(ImageFilter.GaussianBlur(60)).resize(size)
   top, bottom = CARD_BOX[1], CARD_BOX[3]
   image.paste(Image.new("RGB", size, "#7c68b8"), (0, 0), roundedMask(size, (56, 46, 404, 140), 26))
   card = gradient(size, CARD_TOP, CARD_BOTTOM, top, bottom)
   image.paste(card, (0, 0), roundedMask(size, CARD_BOX, 30))
   return image.convert("RGBA").resize((WINDOW_W, WINDOW_H), Image.LANCZOS)

class MathsQuiz:

   def __init__(self, root):
      self.root = root
      self.root.title("Maths Quiz")
      self.root.resizable(False, False)
      x = (root.winfo_screenwidth() - WINDOW_W) // 2 # centre window on screen
      y = max(0, (root.winfo_screenheight() - WINDOW_H) // 2 - 30)
      self.root.geometry(f"{WINDOW_W}x{WINDOW_H}+{x}+{y}")
      self.canvas = tk.Canvas(root, width=WINDOW_W, height=WINDOW_H, bg=BG, highlightthickness=0)
      self.canvas.pack()
      families = set(tkfont.families(root))
      self.family = next((f for f in ("Inter", "Segoe UI", "Helvetica Neue") if f in families), "Helvetica")
      self.thin = next((f for f in ("Inter Light", "Segoe UI Light") if f in families), self.family)
      self.background = makeBackground()
      self.background_photo = ImageTk.PhotoImage(self.background)
      self.shapes = {} # cache drawn shapes so we don't remake them every time
      self.jobs = [] # track scheduled timers so we can cancel on screen change
      self.entry = None
      self.difficulty = None
      self.score = 0
      self.question_number = 0
      self.attempt = 1
      self.correct_answer = 0
      self.locked = True
      self.root.bind("<Return>", lambda event: self.submitAnswer())
      self.displayMenu()

   def later(self, delay, action): # save timer id so it gets cleared if user leaves screen
      self.jobs.append(self.root.after(delay, action))

   def newScreen(self): # wipe canvas and old timers before drawing the next view
      for job in self.jobs:
         self.root.after_cancel(job)
      self.jobs = []
      if self.entry:
         self.entry.destroy()
         self.entry = None
      self.canvas.delete("all")
      self.canvas.create_image(0, 0, image=self.background_photo, anchor="nw")

   def text(self, x, y, content, size, colour=INK, anchor="w", thin=False, bold=False, **options):
      font = (self.thin if thin else self.family, -size, "bold" if bold else "normal") # negative size means pixels
      return self.canvas.create_text(x, y, text=content, font=font, fill=colour, anchor=anchor, **options)

   def shape(self, box, fill, outline=None): # crop card area behind shape so transparency looks right
      key = (box, fill, outline)
      if key not in self.shapes:
         x0, y0, x1, y1 = box
         w, h = x1 - x0, y1 - y0
         big = self.background.crop(box).resize((w * SCALE, h * SCALE)).convert("RGBA")
         layer = Image.new("RGBA", big.size, (0, 0, 0, 0))
         ImageDraw.Draw(layer).rounded_rectangle(
            (0, 0, w * SCALE - 1, h * SCALE - 1), h * SCALE // 2,
            fill=fill, outline=outline, width=SCALE)
         big.alpha_composite(layer)
         self.shapes[key] = ImageTk.PhotoImage(big.resize((w, h), Image.LANCZOS))
      return self.shapes[key]

   def pill(self, label):
      box = (290, 89, 396, 121)
      self.canvas.create_image(box[0], box[1], anchor="nw",
                               image=self.shape(box, (30, 15, 70, 55), (30, 15, 70, 110)))
      self.text(343, 105, label, 14, anchor="center")

   def button(self, box, command, tag): # clickable canvas area with hover highlight
      normal = self.shape(box, (30, 15, 70, 45))
      hover = self.shape(box, (30, 15, 70, 90))
      item = self.canvas.create_image(box[0], box[1], anchor="nw", image=normal, tags=tag)
      self.canvas.tag_bind(tag, "<Enter>", lambda e: (self.canvas.itemconfig(item, image=hover),
                                                     self.canvas.config(cursor="hand2")))
      self.canvas.tag_bind(tag, "<Leave>", lambda e: (self.canvas.itemconfig(item, image=normal),
                                                     self.canvas.config(cursor="")))
      self.canvas.tag_bind(tag, "<ButtonRelease-1>", lambda e: (self.canvas.config(cursor=""), command()))

   def footer(self, title, subtitle):
      self.text(66, 509, title, 44, bold=True)
      self.text(66, 548, subtitle, 16, SOFT_INK)

   def displayMenu(self):
      self.locked = True
      self.newScreen()
      self.text(62, 138, "01", 96, thin=True)
      self.pill("Maths")
      for index, level in enumerate(DIFFICULTY_RANGES): # stack difficulty buttons down the card
         y = 222 + index * 72
         tag = f"level{index}"
         self.button((64, y, 396, y + 60), lambda lvl=level: self.startQuiz(lvl), tag)
         self.text(90, y + 20, level, 18, bold=True, tags=tag)
         self.text(90, y + 42, DIFFICULTY_DESCRIPTIONS[level].capitalize(), 13, SOFT_INK, tags=tag)
         self.text(366, y + 30, "→", 22, anchor="center", tags=tag)
      self.footer("Quiz", "Select a difficulty level")

   def startQuiz(self, difficulty):
      self.difficulty = difficulty
      self.score = 0
      self.question_number = 0
      self.nextQuestion()

   def nextQuestion(self):
      self.question_number += 1
      if self.question_number > TOTAL_QUESTIONS: # done all questions, go to results
         self.displayResults()
         return
      self.attempt = 1
      self.locked = False
      num1 = randomInt(self.difficulty)
      num2 = randomInt(self.difficulty)
      operator = decideOperation()
      self.correct_answer = num1 + num2 if operator == "+" else num1 - num2
      self.displayProblem(f"{num1} {operator} {num2}")

   def displayProblem(self, problem):
      self.newScreen()
      self.text(62, 138, f"{self.question_number:02d}", 96, thin=True)
      self.pill(self.difficulty)
      self.score_item = self.text(396, 142, f"Score {self.score}", 14, SOFT_INK, anchor="e")
      self.canvas.create_line(66, 196, 394, 196, fill="#8470cc", width=3, capstyle="round")
      self.progress = self.canvas.create_line(66, 196, 66, 196, fill=INK, width=3, capstyle="round")
      self.animateProgress(66 + 328 * (self.question_number - 1) / TOTAL_QUESTIONS,
                           66 + 328 * self.question_number / TOTAL_QUESTIONS)
      self.text(230, 262, problem, 52, anchor="center", thin=True)
      box = (110, 318, 350, 374)
      self.canvas.create_image(box[0], box[1], anchor="nw", image=self.shape(box, FIELD))
      self.entry = tk.Entry(self.root, width=9, font=(self.family, -26), justify="center", bg=FIELD,
                            fg=INK, insertbackground=INK, disabledbackground=FIELD,
                            disabledforeground=INK, relief="flat", bd=0, highlightthickness=0)
      self.entry_item = self.canvas.create_window(230, 346, window=self.entry)
      self.entry.focus_set()
      self.feedback = self.text(230, 410, "", 15, anchor="center", bold=True, width=320, justify="center")
      self.button((342, 498, 394, 550), self.submitAnswer, "submit")
      self.text(368, 523, "→", 24, anchor="center", tags="submit")
      self.footer("Solve", "Type your answer, press Enter")

   def animateProgress(self, current, target): # ease progress bar across
      current += (target - current) * 0.25 if current < target - 1 else target - current
      self.canvas.coords(self.progress, 66, 196, current, 196)
      if current < target:
         self.later(16, lambda: self.animateProgress(current, target))

   def setFeedback(self, message, colour):
      self.canvas.itemconfig(self.feedback, text=message, fill=colour)

   def shakeEntry(self, step=0): # wiggle input box on wrong/bad entry
      offsets = [-10, 10, -8, 8, -5, 5, -2, 2, 0]
      self.canvas.coords(self.entry_item, 230 + offsets[step], 346)
      if step + 1 < len(offsets):
         self.later(30, lambda: self.shakeEntry(step + 1))

   def floatPoints(self, points, step=0, item=None): # float +points up and fade it out
      item = item or self.text(230, 300, f"+{points}", 24, GREEN, anchor="center", bold=True)
      self.canvas.coords(item, 372, 340 - step * 4)
      self.canvas.itemconfig(item, fill=blend(GREEN, "#ac97f7", step / 14))
      if step < 14:
         self.later(30, lambda: self.floatPoints(points, step + 1, item))
      else:
         self.canvas.delete(item)

   def isCorrect(self, user_answer):
      return user_answer == self.correct_answer

   def submitAnswer(self):
      if self.locked:
         return
      try:
         user_answer = int(self.entry.get().strip())
      except ValueError: # catch non-integers like letters or blank
         self.setFeedback("Please enter a whole number.", INK)
         self.shakeEntry()
         return
      if self.isCorrect(user_answer):
         points = POINTS_FIRST_ATTEMPT if self.attempt == 1 else POINTS_SECOND_ATTEMPT
         self.score += points
         self.canvas.itemconfig(self.score_item, text=f"Score {self.score}")
         self.floatPoints(points)
         self.finishQuestion(f"✓ Correct! +{points} points.", GREEN)
      elif self.attempt == 1: # give them a second shot
         self.attempt = 2
         self.entry.delete(0, tk.END)
         self.setFeedback("✗ Not quite. Try once more!", RED)
         self.shakeEntry()
      else: # out of tries
         self.shakeEntry()
         self.finishQuestion(f"✗ Wrong. The correct answer was {self.correct_answer}.", RED)

   def finishQuestion(self, message, colour): # block more submits while showing result
      self.locked = True
      self.entry.config(state="disabled")
      self.setFeedback(message, colour)
      self.later(FEEDBACK_DELAY_MS, self.nextQuestion)

   def displayResults(self):
      self.locked = True
      self.newScreen()
      grade = gradeFor(self.score)
      self.result_score = self.text(62, 138, "00", 96, thin=True)
      self.pill(f"Grade {grade}")
      self.text(66, 206, f"out of {TOTAL_QUESTIONS * POINTS_FIRST_ATTEMPT} points", 16, SOFT_INK)
      self.text(66, 300, "Would you like to play again?", 18)
      for x, label, command, tag in ((66, "Yes", self.displayMenu, "yes"), (204, "No", self.root.destroy, "no")):
         self.button((x, 328, x + 124, 378), command, tag)
         self.text(x + 62, 353, label, 16, anchor="center", bold=True, tags=tag)
      self.footer("Done", f"{self.difficulty} quiz complete")
      self.countUp(0, grade)

   def countUp(self, shown, grade): # roll score up to final value
      shown = min(self.score, shown + max(1, self.score // 30))
      self.canvas.itemconfig(self.result_score, text=f"{shown:02d}")
      if shown < self.score:
         self.later(25, lambda: self.countUp(shown, grade))
      elif grade == "A+": # confetti only for top grade
         self.launchConfetti()

   def launchConfetti(self): # drop rectangles down and clean them up after
      pieces = []
      for _ in range(60):
         x, y, size = random.randint(40, 410), random.randint(-200, -10), random.randint(5, 9)
         item = self.canvas.create_rectangle(x, y, x + size, y + size,
                                             fill=random.choice(CONFETTI_COLOURS), width=0)
         pieces.append((item, random.uniform(5, 10), random.uniform(-1.5, 1.5)))
      def fall(frame=0):
         for item, speed, drift in pieces:
            self.canvas.move(item, drift, speed)
         if frame < 90:
            self.later(30, lambda: fall(frame + 1))
         else:
            for item, _, _ in pieces:
               self.canvas.delete(item)
      fall()

def main():
   root = tk.Tk()
   MathsQuiz(root)
   root.mainloop()

if __name__ == "__main__":
   main()