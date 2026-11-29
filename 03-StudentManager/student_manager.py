import os
import tkinter as tk
from dataclasses import dataclass
from tkinter import font as tkfont, messagebox, simpledialog

from PIL import Image, ImageDraw, ImageFilter, ImageTk

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "studentMarks.txt")

MAX_COURSEWORK = 60
MAX_EXAM = 100
MAX_TOTAL = MAX_COURSEWORK + MAX_EXAM

WINDOW_W = 1000
WINDOW_H = 620
CARD_BOX = (30, 48, 970, 590)
PANEL_BOX = (330, 78, 940, 560)
SCALE = 3

BG = "#0b0b0d"
CARD_TOP = "#c6b8fc"
CARD_BOTTOM = "#8d6ff1"
PANEL = "#e6dfff"
INK = "#0e0b16"
SOFT_INK = "#2f2550"

GRADE_COLOURS = {
   "A": "#0b5c33",
   "B": "#0b5c33",
   "C": "#7a4a00",
   "D": "#7a4a00",
   "F": "#8c0f2c",
}

@dataclass
class Student:
   code: str
   name: str
   coursework_marks: list
   exam: int

   @property
   def coursework(self):
      return sum(self.coursework_marks)

   @property
   def total(self):
      return self.coursework + self.exam

   @property
   def percentage(self):
      return self.total / MAX_TOTAL * 100

   @property
   def grade(self):
      pct = self.percentage
      if pct >= 70:
         return "A"
      if pct >= 60:
         return "B"
      if pct >= 50:
         return "C"
      if pct >= 40:
         return "D"
      return "F"

   def details(self):
      return [
         ("Name", self.name),
         ("Student ID", self.code),
         ("Coursework total", f"{self.coursework} / {MAX_COURSEWORK}"),
         ("Exam mark", f"{self.exam} / {MAX_EXAM}"),
         ("Total score", f"{self.total} / {MAX_TOTAL}"),
         ("Overall percentage", f"{self.percentage:.1f}%"),
         ("Grade", self.grade),
      ]

   def toLine(self):
      c1, c2, c3 = self.coursework_marks
      return f"{self.code},{self.name},{c1},{c2},{c3},{self.exam}"

def loadStudents(path):
   students = []
   warnings = []
   with open(path, "r", encoding="utf-8") as file:
      lines = [line.strip() for line in file if line.strip()]
   if not lines:
      raise ValueError("The file is empty.")
   try:
      declared_count = int(lines[0])
   except ValueError:
      raise ValueError("First line must be the number of students.")
   for line_number, line in enumerate(lines[1:], start=2):
      parts = [part.strip() for part in line.split(",")]
      if len(parts) != 6:
         warnings.append(f"Line {line_number}: expected 6 fields, skipped.")
         continue
      try:
         marks = [int(parts[2]), int(parts[3]), int(parts[4])]
         exam = int(parts[5])
      except ValueError:
         warnings.append(f"Line {line_number}: marks must be numbers, skipped.")
         continue
      students.append(Student(parts[0], parts[1], marks, exam))
   if len(students) != declared_count:
      warnings.append(
         f"Header says {declared_count} students but {len(students)} were loaded."
      )
   return students, warnings

def saveStudents(path, students):
   lines = [str(len(students))] + [s.toLine() for s in students]
   with open(path, "w", encoding="utf-8") as file:
      file.write("\n".join(lines) + "\n")

def blend(colour_a, colour_b, t):
   a = [int(colour_a[i:i + 2], 16) for i in (1, 3, 5)]
   b = [int(colour_b[i:i + 2], 16) for i in (1, 3, 5)]
   return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(a, b))

def roundedMask(size, box, radius):
   mask = Image.new("L", size, 0)
   ImageDraw.Draw(mask).rounded_rectangle([v * SCALE for v in box], radius * SCALE, fill=255)
   return mask

def makeBackground():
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
   image.paste(Image.new("RGB", size, PANEL), (0, 0), roundedMask(size, PANEL_BOX, 22))
   return image.resize((WINDOW_W, WINDOW_H), Image.LANCZOS)

class StudentManagerApp:

   def __init__(self, root, students):
      self.root = root
      self.students = students
      self.images = []
      self.root.title("Student Manager")
      self.root.resizable(False, False)
      x = (root.winfo_screenwidth() - WINDOW_W) // 2
      y = max(0, (root.winfo_screenheight() - WINDOW_H) // 2 - 30)
      self.root.geometry(f"{WINDOW_W}x{WINDOW_H}+{x}+{y}")
      self.canvas = tk.Canvas(root, width=WINDOW_W, height=WINDOW_H, bg=BG, highlightthickness=0)
      self.canvas.pack()
      families = set(tkfont.families(root))
      self.family = next((f for f in ("Inter", "Segoe UI", "Helvetica Neue") if f in families), "Helvetica")
      mono = next((f for f in ("Cascadia Mono", "Consolas", "DejaVu Sans Mono") if f in families), "Courier")
      self.background = makeBackground()
      self.images.append(ImageTk.PhotoImage(self.background))
      self.canvas.create_image(0, 0, image=self.images[0], anchor="nw")
      self.text(56, 78, "Students", 38, style="bold")
      self.text(58, 110, "Student Manager", 14, SOFT_INK)
      self.button((56, 134, 304, 170), "1. View all students", lambda: self.renderTable(self.students), "all")
      self.text(60, 178, "2. Find student (name or ID)", 12, SOFT_INK)
      self.canvas.create_image(56, 194, anchor="nw", image=self.shape((56, 194, 304, 230), PANEL))
      self.search_entry = tk.Entry(root, font=(self.family, -15), bg=PANEL, fg=INK,
                                   insertbackground=INK, relief="flat", bd=0, highlightthickness=0)
      self.canvas.create_window(72, 212, window=self.search_entry, anchor="w", width=216)
      self.search_entry.bind("<Return>", lambda event: self.showIndividual())
      self.button((56, 236, 304, 272), "Search", self.showIndividual, "search")
      self.button((56, 282, 304, 318), "3. Highest total score", self.showHighest, "high")
      self.button((56, 324, 304, 360), "4. Lowest total score", self.showLowest, "low")
      self.button((56, 370, 304, 406), "5. Sort student records", self.sortRecords, "sort")
      self.button((56, 412, 304, 448), "6. Add a student record", self.addStudent, "add")
      self.button((56, 454, 304, 490), "7. Delete a student record", self.deleteStudent, "delete")
      self.button((56, 496, 304, 532), "8. Update a student record", self.updateStudent, "update")
      self.button((56, 538, 304, 570), "Quit", self.root.destroy, "quit")
      self.output = tk.Text(root, wrap="none", font=(mono, -13), bg=PANEL, fg=INK, relief="flat",
                            bd=0, highlightthickness=0, spacing1=3, spacing3=3, cursor="arrow",
                            state="disabled", yscrollcommand=self.moveThumb)
      self.canvas.create_window(346, 94, window=self.output, anchor="nw", width=570, height=450)
      self.thumb = self.canvas.create_line(928, 98, 928, 540, fill="#8470cc", width=5,
                                           capstyle="round", state="hidden")
      self.canvas.tag_bind(self.thumb, "<B1-Motion>",
                           lambda e: self.output.yview_moveto((e.y - 98) / 442))
      self.output.tag_config("heading", foreground=SOFT_INK, font=(mono, -13, "bold"))
      self.output.tag_config("muted", foreground="#5b4d87")
      for grade, colour in GRADE_COLOURS.items():
         self.output.tag_config(f"grade{grade}", foreground=colour, font=(mono, -13, "bold"))
      self.clear()
      self.write("Select an option from the menu.", "muted")
      self.lock()

   def text(self, x, y, content, size, colour=INK, anchor="w", style="normal", **options):
      font = (self.family, -size, style)
      return self.canvas.create_text(x, y, text=content, font=font, fill=colour, anchor=anchor, **options)

   def shape(self, box, fill, outline=None):
      x0, y0, x1, y1 = box
      w, h = x1 - x0, y1 - y0
      big = self.background.crop(box).resize((w * SCALE, h * SCALE)).convert("RGBA")
      layer = Image.new("RGBA", big.size, (0, 0, 0, 0))
      ImageDraw.Draw(layer).rounded_rectangle(
         (0, 0, w * SCALE - 1, h * SCALE - 1), h * SCALE // 2, fill=fill, outline=outline, width=SCALE)
      big.alpha_composite(layer)
      image = ImageTk.PhotoImage(big.resize((w, h), Image.LANCZOS))
      self.images.append(image)
      return image

   def button(self, box, label, command, tag):
      normal = self.shape(box, (30, 15, 70, 45))
      hover = self.shape(box, (30, 15, 70, 90))
      item = self.canvas.create_image(box[0], box[1], anchor="nw", image=normal, tags=tag)
      self.text((box[0] + box[2]) // 2, (box[1] + box[3]) // 2, label, 13,
                anchor="center", style="bold", tags=tag)
      self.canvas.tag_bind(tag, "<Enter>", lambda e: (self.canvas.itemconfig(item, image=hover),
                                                     self.canvas.config(cursor="hand2")))
      self.canvas.tag_bind(tag, "<Leave>", lambda e: (self.canvas.itemconfig(item, image=normal),
                                                     self.canvas.config(cursor="")))
      self.canvas.tag_bind(tag, "<ButtonRelease-1>", lambda e: command())

   def moveThumb(self, first, last):
      first, last = float(first), float(last)
      self.canvas.coords(self.thumb, 928, 98 + 442 * first, 928, 98 + 442 * last)
      self.canvas.itemconfig(self.thumb, state="hidden" if last - first >= 1 else "normal")

   def clear(self):
      self.output.config(state="normal")
      self.output.delete("1.0", tk.END)

   def write(self, text, tag=None):
      self.output.insert(tk.END, text, tag)

   def lock(self):
      self.output.config(state="disabled")

   def writeStudent(self, student):
      for label, value in student.details():
         self.write(f"{label:<22}", "muted")
         tag = f"grade{value}" if label == "Grade" else None
         self.write(f"{value}\n", tag)
      self.write("\n")

   def renderTable(self, records, title=None):
      self.clear()
      if title:
         self.write(f"{title}\n\n", "heading")
      header = f"{'ID':<8}{'Name':<22}{'Coursework':>12}{'Exam':>9}{'Overall %':>11}  Grade\n"
      line = "─" * 69 + "\n"
      self.write(header, "heading")
      self.write(line, "muted")
      for s in records:
         row = (
            f"{s.code:<8}{s.name:<22}"
            f"{f'{s.coursework} / {MAX_COURSEWORK}':>12}"
            f"{f'{s.exam} / {MAX_EXAM}':>9}"
            f"{f'{s.percentage:.1f}%':>11}  "
         )
         self.write(row)
         self.write(f"{s.grade}\n", f"grade{s.grade}")
      average = sum(s.percentage for s in records) / len(records) if records else 0.0
      self.write(line, "muted")
      self.write(f"{'Total students in class':<26}", "muted")
      self.write(f"{len(records)}\n")
      self.write(f"{'Average percentage':<26}", "muted")
      self.write(f"{average:.1f}%\n")
      self.lock()

   def showIndividual(self):
      typed = self.search_entry.get().strip()
      query = typed.lower()
      if not query:
         messagebox.showwarning("Search", "Please enter a student name or ID.")
         return
      matches = [
         s for s in self.students if query == s.code.lower() or query in s.name.lower()
      ]
      self.clear()
      if not matches:
         self.write(f"No student found matching '{typed}'.", "muted")
      for s in matches:
         self.writeStudent(s)
      self.lock()

   def showExtreme(self, title, pick, key):
      target = key(pick(self.students, key=key))
      winners = [s for s in self.students if key(s) == target]
      self.clear()
      self.write(f"{title}\n\n", "heading")
      for s in winners:
         self.writeStudent(s)
      self.lock()

   def showHighest(self):
      self.showExtreme("Student with the highest total score", max, lambda s: s.total)

   def showLowest(self):
      self.showExtreme("Student with the lowest total score", min, lambda s: s.total)

   def sortRecords(self):
      order = simpledialog.askstring(
         "Sort Records",
         "Sort order: type 'asc' (ascending) or 'desc' (descending):"
      )
      if order is None:
         return
      choice = order.strip().lower()
      if choice not in ("asc", "desc", "ascending", "descending"):
         messagebox.showwarning("Sort Records", "Please enter 'asc' or 'desc'.")
         return
      reverse = choice in ("desc", "descending")
      sorted_list = sorted(self.students, key=lambda s: s.total, reverse=reverse)
      direction = "Descending" if reverse else "Ascending"
      self.renderTable(sorted_list, f"Sorted by Total Score ({direction})")

   def promptMarks(self):
      raw = simpledialog.askstring(
         "Marks",
         f"Enter 3 coursework marks (0-20 each) and exam mark (0-{MAX_EXAM})\nseparated by commas (e.g. 15, 18, 16, 75):"
      )
      if raw is None:
         return None
      parts = [p.strip() for p in raw.split(",")]
      if len(parts) != 4:
         messagebox.showwarning("Invalid Marks", "Enter exactly 4 numbers separated by commas.")
         return None
      try:
         c1, c2, c3, exam = (int(p) for p in parts)
      except ValueError:
         messagebox.showwarning("Invalid Marks", "All marks must be whole numbers.")
         return None
      if any(m < 0 or m > 20 for m in (c1, c2, c3)) or not (0 <= exam <= MAX_EXAM):
         messagebox.showwarning("Invalid Marks", f"Coursework marks must be 0-20 and exam 0-{MAX_EXAM}.")
         return None
      return [c1, c2, c3], exam

   def persist(self):
      saveStudents(DATA_FILE, self.students)

   def addStudent(self):
      code = simpledialog.askstring("Add Student", "Enter Student ID:")
      if code is None:
         return
      code = code.strip()
      if not code:
         messagebox.showwarning("Add Student", "Student ID cannot be empty.")
         return
      if any(s.code.lower() == code.lower() for s in self.students):
         messagebox.showwarning("Add Student", f"A student with ID '{code}' already exists.")
         return
      name = simpledialog.askstring("Add Student", "Enter Student Name:")
      if name is None:
         return
      name = name.strip()
      if not name:
         messagebox.showwarning("Add Student", "Student name cannot be empty.")
         return
      result = self.promptMarks()
      if result is None:
         return
      marks, exam = result
      new_student = Student(code, name, marks, exam)
      self.students.append(new_student)
      self.persist()
      self.clear()
      self.write("Added student record:\n\n", "heading")
      self.writeStudent(new_student)
      self.lock()

   def findByNameOrId(self, prompt_text):
      term = simpledialog.askstring("Select Student", prompt_text)
      if term is None:
         return None
      query = term.strip().lower()
      if not query:
         messagebox.showwarning("Select Student", "Please enter a name or student ID.")
         return None
      matches = [s for s in self.students if query == s.code.lower() or query in s.name.lower()]
      if not matches:
         messagebox.showinfo("Not Found", f"No student matching '{term.strip()}'.")
         return None
      if len(matches) > 1:
         exact_id = [s for s in matches if query == s.code.lower()]
         if len(exact_id) == 1:
            return exact_id[0]
         names = ", ".join(f"{s.name} ({s.code})" for s in matches)
         messagebox.showinfo("Multiple Matches", f"Multiple matches found: {names}\nBe more specific.")
         return None
      return matches[0]

   def deleteStudent(self):
      target = self.findByNameOrId("Enter student name or ID to delete:")
      if target is None:
         return
      confirm = messagebox.askyesno("Confirm Delete", f"Delete {target.name} ({target.code})?")
      if not confirm:
         return
      self.students.remove(target)
      self.persist()
      self.clear()
      self.write(f"Deleted {target.name} ({target.code}) and updated studentMarks.txt.\n", "heading")
      self.lock()

   def updateStudent(self):
      target = self.findByNameOrId("Enter student name or ID to update:")
      if target is None:
         return
      choice = simpledialog.askstring(
         "Update Field",
         f"Updating {target.name} ({target.code})\nChoose field to update:\n"
         "1. Name\n2. Student ID\n3. Coursework marks (3 marks)\n4. Exam mark\n5. All marks"
      )
      if choice is None:
         return
      pick = choice.strip().lower()
      if pick in ("1", "name"):
         val = simpledialog.askstring("Update Name", "Enter new name:", initialvalue=target.name)
         if val and val.strip():
            target.name = val.strip()
      elif pick in ("2", "id", "student id"):
         val = simpledialog.askstring("Update ID", "Enter new Student ID:", initialvalue=target.code)
         if val and val.strip():
            target.code = val.strip()
      elif pick in ("3", "coursework"):
         raw = simpledialog.askstring("Update Coursework", "Enter 3 coursework marks (0-20 each) separated by commas:")
         if raw is None:
            return
         parts = [p.strip() for p in raw.split(",")]
         if len(parts) != 3:
            messagebox.showwarning("Invalid Input", "Enter 3 numbers separated by commas.")
            return
         try:
            marks = [int(p) for p in parts]
         except ValueError:
            messagebox.showwarning("Invalid Input", "Coursework marks must be whole numbers.")
            return
         if any(m < 0 or m > 20 for m in marks):
            messagebox.showwarning("Invalid Input", "Each coursework mark must be 0-20.")
            return
         target.coursework_marks = marks
      elif pick in ("4", "exam"):
         val = simpledialog.askinteger("Update Exam", f"Enter new exam mark (0-{MAX_EXAM}):", minvalue=0, maxvalue=MAX_EXAM)
         if val is not None:
            target.exam = val
      elif pick in ("5", "all", "all marks"):
         res = self.promptMarks()
         if res is None:
            return
         target.coursework_marks, target.exam = res
      else:
         messagebox.showwarning("Update Student", "Invalid option selected.")
         return
      self.persist()
      self.clear()
      self.write("Updated student record:\n\n", "heading")
      self.writeStudent(target)
      self.lock()

def main():
   root = tk.Tk()
   root.withdraw()
   try:
      students, warnings = loadStudents(DATA_FILE)
   except FileNotFoundError:
      messagebox.showerror("File not found", f"Could not find:\n{DATA_FILE}")
      root.destroy()
      return
   except ValueError as error:
      messagebox.showerror("Invalid file", str(error))
      root.destroy()
      return
   if not students:
      messagebox.showerror("No data", "No valid student records were found.")
      root.destroy()
      return
   if warnings:
      messagebox.showwarning("Warnings while loading", "\n".join(warnings))
   StudentManagerApp(root, students)
   root.deiconify()
   root.mainloop()

if __name__ == "__main__":
   main()