import os
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "studentMarks.txt") # Look for studentMarks.txt in the same folder as this script

MAX_COURSEWORK = 60 # Marks available: three coursework marks out of 20 plus an exam out of 100
MAX_EXAM = 100
MAX_TOTAL = MAX_COURSEWORK + MAX_EXAM

WINDOW_W = 940
WINDOW_H = 580

BG = "#1e1e2e" # Colour palette used across the whole interface
CARD = "#2a2a3d"
OUTPUT_BG = "#181825"
ENTRY_BG = "#33334d"
ENTRY_BORDER = "#44445f"
TEXT = "#e6e6f0"
MUTED = "#9aa0b8"
ACCENT = "#7aa2f7"
ACCENT_HOVER = "#93b4ff"
GREEN = "#7ed99b"
RED = "#f7768e"
AMBER = "#e0af68"
GREY = "#44445f"
GREY_HOVER = "#585878"

FONT = "Helvetica"
MONO = "Courier"

GRADE_COLOURS = { # Colour of each grade in the output
   "A": GREEN,
   "B": GREEN,
   "C": AMBER,
   "D": AMBER,
   "F": RED,
}

@dataclass # One student's record, with total, percentage and grade calculated from the marks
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
   def percentage(self): # Overall percentage out of the 160 total marks
      return self.total / MAX_TOTAL * 100

   @property
   def grade(self): # A is 70 and above, B is 60 to 69, C is 50 to 59, D is 40 to 49, F is below 40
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

   def details(self): # Labels and values used when showing one student's record
      return [
         ("Name", self.name),
         ("Student ID", self.code),
         ("Coursework total", f"{self.coursework} / {MAX_COURSEWORK}"),
         ("Exam mark", f"{self.exam} / {MAX_EXAM}"),
         ("Total score", f"{self.total} / {MAX_TOTAL}"),
         ("Overall percentage", f"{self.percentage:.1f}%"),
         ("Grade", self.grade),
      ]

def loadStudents(path): # Read the marks file and return the students plus any warnings about bad lines
   students = []
   warnings = []
   with open(path, "r", encoding="utf-8") as file:
      lines = [line.strip() for line in file if line.strip()] # Read all non blank lines
   if not lines:
      raise ValueError("The file is empty.")
   try: # The first line gives the number of students
      declared_count = int(lines[0])
   except ValueError:
      raise ValueError("First line must be the number of students.")
   for line_number, line in enumerate(lines[1:], start=2): # Read each student line, starting after the header line
      parts = [part.strip() for part in line.split(",")]
      if len(parts) != 6: # Each line needs a code, a name, three coursework marks and an exam mark
         warnings.append(f"Line {line_number}: expected 6 fields, skipped.")
         continue
      try:
         marks = [int(parts[2]), int(parts[3]), int(parts[4])] # Marks must be whole numbers; bad lines are skipped with a warning
         exam = int(parts[5])
      except ValueError:
         warnings.append(f"Line {line_number}: marks must be numbers, skipped.")
         continue
      students.append(Student(parts[0], parts[1], marks, exam))
   if len(students) != declared_count: # Warn if the header count does not match the number of students loaded
      warnings.append(
         f"Header says {declared_count} students but {len(students)} were loaded."
      )
   return students, warnings

class FlatButton(tk.Label): # Custom button built from a Label so colours and hover work on every operating system

   def __init__(self, parent, text, command, bg, hover, fg=BG, width=24):
      super().__init__(
         parent,
         text=text,
         bg=bg,
         fg=fg,
         width=width,
         pady=8,
         font=(FONT, 11, "bold"),
         cursor="hand2",
      )
      self.command = command
      self.base = bg
      self.hover = hover
      self.bind("<Enter>", lambda event: self.config(bg=self.hover))
      self.bind("<Leave>", lambda event: self.config(bg=self.base))
      self.bind("<ButtonRelease-1>", lambda event: self.command())

class StudentManagerApp:

   def __init__(self, root, students):
      self.root = root
      self.students = students
      self.root.title("Student Manager")
      self.root.configure(bg=BG)
      self.centreWindow()
      menu_frame = tk.Frame(self.root, bg=CARD, padx=16, pady=16) # Left side: menu buttons and search box
      menu_frame.pack(side="left", fill="y")
      tk.Label(
         menu_frame, text="Student Manager", bg=CARD, fg=TEXT, font=(FONT, 18, "bold")
      ).pack(pady=(4, 4))
      tk.Frame(menu_frame, bg=ACCENT, width=80, height=3).pack(pady=(0, 18))
      FlatButton(
         menu_frame,
         text="1. View all students",
         command=self.showAll,
         bg=ACCENT,
         hover=ACCENT_HOVER,
      ).pack(pady=5)
      tk.Label(
         menu_frame,
         text="2. Find a student by name or ID",
         bg=CARD,
         fg=MUTED,
         font=(FONT, 10),
      ).pack(pady=(18, 4))
      self.search_entry = tk.Entry( # Entry box for searching by name or ID
         menu_frame,
         width=26,
         font=(FONT, 12),
         bg=ENTRY_BG,
         fg=TEXT,
         insertbackground=TEXT,
         relief="flat",
         highlightthickness=2,
         highlightbackground=ENTRY_BORDER,
         highlightcolor=ACCENT,
      )
      self.search_entry.pack(pady=4, ipady=4)
      self.search_entry.bind("<Return>", lambda event: self.showIndividual())
      FlatButton(
         menu_frame,
         text="Search",
         command=self.showIndividual,
         bg=ACCENT,
         hover=ACCENT_HOVER,
      ).pack(pady=5)
      FlatButton(
         menu_frame,
         text="3. Highest total score",
         command=self.showHighest,
         bg=GREEN,
         hover="#9be8b3",
      ).pack(pady=(18, 5))
      FlatButton(
         menu_frame,
         text="4. Lowest total score",
         command=self.showLowest,
         bg=AMBER,
         hover="#f0c27f",
      ).pack(pady=5)
      FlatButton(
         menu_frame,
         text="Quit",
         command=self.root.destroy,
         bg=GREY,
         hover=GREY_HOVER,
         fg=TEXT,
      ).pack(side="bottom", pady=4)
      output_frame = tk.Frame(self.root, bg=BG, padx=14, pady=14)
      output_frame.pack(side="right", fill="both", expand=True)
      scrollbar = tk.Scrollbar(output_frame)
      scrollbar.pack(side="right", fill="y")
      self.output = tk.Text( # Read only text box that displays all results
         output_frame,
         wrap="none",
         font=(MONO, 11),
         bg=OUTPUT_BG,
         fg=TEXT,
         relief="flat",
         padx=14,
         pady=12,
         state="disabled",
         yscrollcommand=scrollbar.set,
      )
      self.output.pack(side="left", fill="both", expand=True)
      scrollbar.config(command=self.output.yview)
      self.output.tag_config("heading", foreground=ACCENT, font=(MONO, 11, "bold"))
      self.output.tag_config("muted", foreground=MUTED)
      for grade, colour in GRADE_COLOURS.items():
         self.output.tag_config(f"grade{grade}", foreground=colour, font=(MONO, 11, "bold"))
      self.clear()
      self.write("Select an option from the menu.", "muted")
      self.lock()
      self.fadeWindow()

   def centreWindow(self):
      self.root.update_idletasks()
      x = (self.root.winfo_screenwidth() - WINDOW_W) // 2
      y = (self.root.winfo_screenheight() - WINDOW_H) // 2
      self.root.geometry(f"{WINDOW_W}x{WINDOW_H}+{x}+{y}")

   def fadeWindow(self, step=0):
      alpha = min(1.0, step / 8)
      try:
         self.root.attributes("-alpha", alpha)
      except tk.TclError:
         return
      if alpha < 1.0:
         self.root.after(20, lambda: self.fadeWindow(step + 1))

   def clear(self): # The output box is read only, so unlock it before changing the text and lock it afterwards
      self.output.config(state="normal")
      self.output.delete("1.0", tk.END)

   def write(self, text, tag=None):
      self.output.insert(tk.END, text, tag)

   def lock(self):
      self.output.config(state="disabled")

   def writeStudent(self, student): # Write one student's full record, colouring the grade
      for label, value in student.details():
         self.write(f"{label:<22}", "muted")
         tag = f"grade{value}" if label == "Grade" else None
         self.write(f"{value}\n", tag)
      self.write("\n")

   def showAll(self): # Show every student in a table, with the class size and average percentage
      self.clear()
      header = f"{'ID':<8}{'Name':<22}{'Coursework':>12}{'Exam':>9}{'Overall %':>11}  Grade\n" # Table header; column widths must match the row formatting below
      line = "─" * 69 + "\n"
      self.write(header, "heading")
      self.write(line, "muted")
      for s in self.students:
         row = (
            f"{s.code:<8}{s.name:<22}"
            f"{f'{s.coursework} / {MAX_COURSEWORK}':>12}"
            f"{f'{s.exam} / {MAX_EXAM}':>9}"
            f"{f'{s.percentage:.1f}%':>11}  "
         )
         self.write(row)
         self.write(f"{s.grade}\n", f"grade{s.grade}")
      average = sum(s.percentage for s in self.students) / len(self.students) # Average of every student's overall percentage
      self.write(line, "muted")
      self.write(f"{'Total students in class':<26}", "muted")
      self.write(f"{len(self.students)}\n")
      self.write(f"{'Average percentage':<26}", "muted")
      self.write(f"{average:.1f}%\n")
      self.lock()

   def showIndividual(self): # Search by ID or name and show every matching record
      typed = self.search_entry.get().strip()
      query = typed.lower()
      if not query:
         messagebox.showwarning("Search", "Please enter a student name or ID.")
         return
      matches = [ # Match the ID exactly, or the name as a partial match ignoring case
         s for s in self.students if query == s.code.lower() or query in s.name.lower()
      ]
      self.clear()
      if not matches:
         self.write(f"No student found matching '{typed}'.", "muted")
      for s in matches:
         self.writeStudent(s)
      self.lock()

   def showExtreme(self, title, pick, key): # Show every student matching the best or worst total, so ties appear together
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

def main(): # Load the data, then create the window and start the app
   root = tk.Tk()
   root.withdraw()
   try: # Load the data file; show an error and exit if it is missing or invalid
      students, warnings = loadStudents(DATA_FILE)
   except FileNotFoundError:
      messagebox.showerror("File not found", f"Could not find:\n{DATA_FILE}")
      root.destroy()
      return
   except ValueError as error:
      messagebox.showerror("Invalid file", str(error))
      root.destroy()
      return
   if not students: # Stop if no valid student records were loaded
      messagebox.showerror("No data", "No valid student records were found.")
      root.destroy()
      return
   if warnings: # Warn about any skipped lines but still open the app
      messagebox.showwarning("Warnings while loading", "\n".join(warnings))
   StudentManagerApp(root, students)
   root.deiconify()
   root.mainloop()

if __name__ == "__main__": # Run the app only when this file is executed directly
   main()