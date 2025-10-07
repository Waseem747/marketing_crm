import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, timedelta
import json
import re
import os
from typing import List, Dict, Any
import random

# File to store tasks
TASKS_FILE = "tasks.json"

class Task:
    def __init__(self, title: str, description: str = "", priority: str = "Medium", 
                 due_date: str = "", completed: bool = False, created_at: str = None):
        self.title = title
        self.description = description
        self.priority = priority
        self.due_date = due_date
        self.completed = completed
        self.created_at = created_at or datetime.now().strftime("%Y-%m-%d %H:%M")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "due_date": self.due_date,
            "completed": self.completed,
            "created_at": self.created_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        return cls(
            data["title"],
            data["description"],
            data["priority"],
            data["due_date"],
            data["completed"],
            data["created_at"]
        )

class TaskAssistant:
    def __init__(self):
        self.tasks: List[Task] = []
        self.load_tasks()
    
    def load_tasks(self):
        """Load tasks from JSON file"""
        if os.path.exists(TASKS_FILE):
            try:
                with open(TASKS_FILE, 'r') as f:
                    tasks_data = json.load(f)
                    self.tasks = [Task.from_dict(task) for task in tasks_data]
            except (json.JSONDecodeError, KeyError):
                self.tasks = []
        else:
            self.tasks = []
    
    def save_tasks(self):
        """Save tasks to JSON file"""
        with open(TASKS_FILE, 'w') as f:
            json.dump([task.to_dict() for task in self.tasks], f, indent=2)
    
    def add_task(self, task: Task):
        """Add a new task"""
        self.tasks.append(task)
        self.save_tasks()
    
    def delete_task(self, index: int):
        """Delete a task by index"""
        if 0 <= index < len(self.tasks):
            del self.tasks[index]
            self.save_tasks()
    
    def toggle_complete(self, index: int):
        """Toggle task completion status"""
        if 0 <= index < len(self.tasks):
            self.tasks[index].completed = not self.tasks[index].completed
            self.save_tasks()
    
    def update_task(self, index: int, task: Task):
        """Update an existing task"""
        if 0 <= index < len(self.tasks):
            self.tasks[index] = task
            self.save_tasks()
    
    def parse_natural_language(self, text: str) -> Task:
        """Parse natural language input to create a task"""
        # Clean the input
        text = text.strip()
        if not text:
            raise ValueError("Task description cannot be empty")
        
        # Initialize task components
        title = text
        description = ""
        priority = "Medium"
        due_date = ""
        
        # Priority detection
        if any(word in text.lower() for word in ["urgent", "asap", "critical", "emergency"]):
            priority = "High"
        elif any(word in text.lower() for word in ["low", "whenever", "someday"]):
            priority = "Low"
        
        # Date/time detection patterns
        today = datetime.now()
        
        # Tomorrow pattern
        if "tomorrow" in text.lower():
            due_date = (today + timedelta(days=1)).strftime("%Y-%m-%d")
            title = re.sub(r'\btomorrow\b', '', title, flags=re.IGNORECASE).strip()
        
        # Today pattern
        elif "today" in text.lower():
            due_date = today.strftime("%Y-%m-%d")
            title = re.sub(r'\btoday\b', '', title, flags=re.IGNORECASE).strip()
        
        # Specific date pattern (e.g., "on 2023-12-25")
        date_match = re.search(r'\b(\d{4}-\d{2}-\d{2})\b', text)
        if date_match:
            due_date = date_match.group(1)
            title = title.replace(date_match.group(1), "").strip()
        
        # Time pattern (e.g., "at 3pm")
        time_match = re.search(r'\bat\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b', text, re.IGNORECASE)
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2)) if time_match.group(2) else 0
            period = time_match.group(3).lower() if time_match.group(3) else ""
            
            if period == "pm" and hour != 12:
                hour += 12
            elif period == "am" and hour == 12:
                hour = 0
            
            # If no date was set, use today
            if not due_date:
                due_date = today.strftime("%Y-%m-%d")
            
            # Add time to due date
            due_date += f" {hour:02d}:{minute:02d}"
            title = re.sub(r'\bat\s+\d{1,2}(?::\d{2})?\s*(am|pm)?\b', '', title, flags=re.IGNORECASE).strip()
        
        # Clean up extra spaces and punctuation
        title = re.sub(r'\s+', ' ', title).strip('.,;: ')
        
        return Task(title, description, priority, due_date)

class TaskAssistantGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Task Assistant")
        self.root.geometry("900x600")
        self.root.minsize(800, 500)
        
        # Set up dark mode as default
        self.dark_mode = True
        self.setup_styles()
        
        # Initialize task assistant
        self.assistant = TaskAssistant()
        
        # Create UI
        self.create_widgets()
        self.refresh_task_list()
        
        # Bind keyboard shortcuts
        self.root.bind('<Control-n>', lambda e: self.add_task_dialog())
        self.root.bind('<Delete>', lambda e: self.delete_selected_task())
        self.root.bind('<space>', lambda e: self.toggle_selected_task())
    
    def setup_styles(self):
        """Configure styles for dark/light mode"""
        if self.dark_mode:
            self.bg_color = "#2b2b2b"
            self.fg_color = "#ffffff"
            self.entry_bg = "#3c3c3c"
            self.button_bg = "#4a4a4a"
            self.button_fg = "#ffffff"
            self.list_bg = "#3c3c3c"
            self.list_fg = "#ffffff"
            self.highlight_bg = "#5a5a5a"
            self.tree_bg = "#3c3c3c"
            self.tree_fg = "#ffffff"
            self.tree_alt_bg = "#4a4a4a"
        else:
            self.bg_color = "#f0f0f0"
            self.fg_color = "#000000"
            self.entry_bg = "#ffffff"
            self.button_bg = "#e0e0e0"
            self.button_fg = "#000000"
            self.list_bg = "#ffffff"
            self.list_fg = "#000000"
            self.highlight_bg = "#d0d0d0"
            self.tree_bg = "#ffffff"
            self.tree_fg = "#000000"
            self.tree_alt_bg = "#f8f8f8"
        
        self.root.configure(bg=self.bg_color)
    
    def toggle_theme(self):
        """Toggle between dark and light mode"""
        self.dark_mode = not self.dark_mode
        self.setup_styles()
        self.refresh_styles()
    
    def refresh_styles(self):
        """Refresh all widget styles after theme change"""
        self.root.configure(bg=self.bg_color)
        
        # Update frame backgrounds
        self.top_frame.configure(bg=self.bg_color)
        self.input_frame.configure(bg=self.bg_color)
        self.list_frame.configure(bg=self.bg_color)
        self.bottom_frame.configure(bg=self.bg_color)
        
        # Update labels
        self.title_label.configure(bg=self.bg_color, fg=self.fg_color)
        self.input_label.configure(bg=self.bg_color, fg=self.fg_color)
        
        # Update input field
        self.task_input.configure(bg=self.entry_bg, fg=self.fg_color, insertbackground=self.fg_color)
        
        # Update buttons
        self.add_btn.configure(bg=self.button_bg, fg=self.button_fg)
        self.theme_btn.configure(bg=self.button_bg, fg=self.button_fg)
        self.suggest_btn.configure(bg=self.button_bg, fg=self.button_fg)
        
        # Update treeview
        self.tree.configure(
            bg=self.tree_bg,
            fg=self.tree_fg,
            fieldbackground=self.tree_bg
        )
        
        # Update treeview style
        style = ttk.Style()
        if self.dark_mode:
            style.map('Treeview', background=[('selected', '#5a5a5a')], foreground=[('selected', 'white')])
        else:
            style.map('Treeview', background=[('selected', '#d0d0d0')], foreground=[('selected', 'black')])
        
        # Refresh task list to apply new styles
        self.refresh_task_list()
    
    def create_widgets(self):
        """Create all GUI widgets"""
        # Top frame with title and theme button
        self.top_frame = tk.Frame(self.root, bg=self.bg_color)
        self.top_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.title_label = tk.Label(
            self.top_frame, 
            text="AI Task Assistant", 
            font=("Arial", 18, "bold"),
            bg=self.bg_color,
            fg=self.fg_color
        )
        self.title_label.pack(side=tk.LEFT)
        
        self.theme_btn = tk.Button(
            self.top_frame,
            text="🌙" if self.dark_mode else "☀️",
            command=self.toggle_theme,
            bg=self.button_bg,
            fg=self.button_fg,
            relief=tk.FLAT,
            width=3
        )
        self.theme_btn.pack(side=tk.RIGHT)
        
        # Input frame
        self.input_frame = tk.Frame(self.root, bg=self.bg_color)
        self.input_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.input_label = tk.Label(
            self.input_frame,
            text="Enter task (e.g., 'Call mom tomorrow at 3pm'):",
            bg=self.bg_color,
            fg=self.fg_color
        )
        self.input_label.pack(anchor=tk.W)
        
        self.task_input = tk.Entry(
            self.input_frame,
            font=("Arial", 12),
            bg=self.entry_bg,
            fg=self.fg_color,
            insertbackground=self.fg_color
        )
        self.task_input.pack(fill=tk.X, pady=5)
        self.task_input.bind('<Return>', lambda e: self.add_task_from_input())
        
        # Button frame
        self.button_frame = tk.Frame(self.root, bg=self.bg_color)
        self.button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.add_btn = tk.Button(
            self.button_frame,
            text="Add Task",
            command=self.add_task_from_input,
            bg=self.button_bg,
            fg=self.button_fg,
            relief=tk.FLAT,
            padx=10
        )
        self.add_btn.pack(side=tk.LEFT)
        
        self.suggest_btn = tk.Button(
            self.button_frame,
            text="Get AI Suggestions",
            command=self.show_suggestions,
            bg=self.button_bg,
            fg=self.button_fg,
            relief=tk.FLAT,
            padx=10
        )
        self.suggest_btn.pack(side=tk.RIGHT)
        
        # Task list frame
        self.list_frame = tk.Frame(self.root, bg=self.bg_color)
        self.list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create treeview for tasks
        columns = ("Title", "Priority", "Due Date", "Status")
        self.tree = ttk.Treeview(
            self.list_frame, 
            columns=columns, 
            show="headings",
            selectmode="browse"
        )
        
        # Configure columns
        self.tree.heading("Title", text="Task")
        self.tree.heading("Priority", text="Priority")
        self.tree.heading("Due Date", text="Due Date")
        self.tree.heading("Status", text="Status")
        
        self.tree.column("Title", width=400)
        self.tree.column("Priority", width=100, anchor=tk.CENTER)
        self.tree.column("Due Date", width=150, anchor=tk.CENTER)
        self.tree.column("Status", width=80, anchor=tk.CENTER)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(self.list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Pack treeview and scrollbar
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Configure treeview style
        style = ttk.Style()
        style.configure("Treeview", 
                       background=self.tree_bg,
                       foreground=self.tree_fg,
                       fieldbackground=self.tree_bg,
                       rowheight=25)
        style.configure("Treeview.Heading", 
                       background=self.button_bg,
                       foreground=self.button_fg,
                       font=("Arial", 10, "bold"))
        
        if self.dark_mode:
            style.map('Treeview', background=[('selected', '#5a5a5a')], foreground=[('selected', 'white')])
        else:
            style.map('Treeview', background=[('selected', '#d0d0d0')], foreground=[('selected', 'black')])
        
        # Context menu
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="Edit Task", command=self.edit_selected_task)
        self.context_menu.add_command(label="Delete Task", command=self.delete_selected_task)
        self.context_menu.add_command(label="Mark Complete", command=self.toggle_selected_task)
        
        self.tree.bind("<Button-3>", self.show_context_menu)
        self.tree.bind("<Double-1>", lambda e: self.edit_selected_task())
        
        # Bottom frame with instructions
        self.bottom_frame = tk.Frame(self.root, bg=self.bg_color)
        self.bottom_frame.pack(fill=tk.X, padx=10, pady=5)
        
        instructions = "Double-click to edit • Right-click for options • Ctrl+N: New task • Delete: Remove • Space: Toggle complete"
        self.instructions_label = tk.Label(
            self.bottom_frame,
            text=instructions,
            bg=self.bg_color,
            fg=self.fg_color,
            font=("Arial", 9)
        )
        self.instructions_label.pack()
    
    def show_context_menu(self, event):
        """Show context menu on right-click"""
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
    
    def add_task_from_input(self):
        """Add task from input field using natural language processing"""
        text = self.task_input.get().strip()
        if not text:
            messagebox.showwarning("Empty Input", "Please enter a task description.")
            return
        
        try:
            task = self.assistant.parse_natural_language(text)
            self.assistant.add_task(task)
            self.task_input.delete(0, tk.END)
            self.refresh_task_list()
            messagebox.showinfo("Success", f"Task added: {task.title}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to parse task: {str(e)}")
    
    def add_task_dialog(self):
        """Open dialog to add a task manually"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add New Task")
        dialog.geometry("400x300")
        dialog.configure(bg=self.bg_color)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Title
        tk.Label(dialog, text="Title:", bg=self.bg_color, fg=self.fg_color).pack(anchor=tk.W, padx=10, pady=(10, 0))
        title_entry = tk.Entry(dialog, width=50, bg=self.entry_bg, fg=self.fg_color)
        title_entry.pack(padx=10, pady=5)
        title_entry.focus()
        
        # Description
        tk.Label(dialog, text="Description (optional):", bg=self.bg_color, fg=self.fg_color).pack(anchor=tk.W, padx=10)
        desc_text = tk.Text(dialog, height=4, width=50, bg=self.entry_bg, fg=self.fg_color)
        desc_text.pack(padx=10, pady=5)
        
        # Priority
        tk.Label(dialog, text="Priority:", bg=self.bg_color, fg=self.fg_color).pack(anchor=tk.W, padx=10)
        priority_var = tk.StringVar(value="Medium")
        priority_frame = tk.Frame(dialog, bg=self.bg_color)
        priority_frame.pack(padx=10, pady=5)
        for priority in ["Low", "Medium", "High"]:
            tk.Radiobutton(
                priority_frame, 
                text=priority, 
                variable=priority_var, 
                value=priority,
                bg=self.bg_color,
                fg=self.fg_color,
                selectcolor=self.entry_bg
            ).pack(side=tk.LEFT, padx=10)
        
        # Due date
        tk.Label(dialog, text="Due Date (YYYY-MM-DD):", bg=self.bg_color, fg=self.fg_color).pack(anchor=tk.W, padx=10)
        date_entry = tk.Entry(dialog, width=20, bg=self.entry_bg, fg=self.fg_color)
        date_entry.pack(padx=10, pady=5)
        
        # Buttons
        btn_frame = tk.Frame(dialog, bg=self.bg_color)
        btn_frame.pack(pady=10)
        
        def save_task():
            title = title_entry.get().strip()
            if not title:
                messagebox.showwarning("Invalid Input", "Title cannot be empty.")
                return
            
            description = desc_text.get("1.0", tk.END).strip()
            priority = priority_var.get()
            due_date = date_entry.get().strip()
            
            # Validate date format if provided
            if due_date:
                try:
                    datetime.strptime(due_date, "%Y-%m-%d")
                except ValueError:
                    messagebox.showerror("Invalid Date", "Please enter date in YYYY-MM-DD format.")
                    return
            
            task = Task(title, description, priority, due_date)
            self.assistant.add_task(task)
            self.refresh_task_list()
            dialog.destroy()
            messagebox.showinfo("Success", "Task added successfully!")
        
        tk.Button(
            btn_frame, 
            text="Save", 
            command=save_task,
            bg=self.button_bg,
            fg=self.button_fg
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame, 
            text="Cancel", 
            command=dialog.destroy,
            bg=self.button_bg,
            fg=self.button_fg
        ).pack(side=tk.LEFT, padx=5)
    
    def refresh_task_list(self):
        """Refresh the task list display"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Add tasks to treeview
        for i, task in enumerate(self.assistant.tasks):
            status = "✓ Done" if task.completed else "○ Pending"
            due_date = task.due_date if task.due_date else "No due date"
            
            # Set tag based on priority and completion
            tags = []
            if task.completed:
                tags.append("completed")
            else:
                tags.append(task.priority.lower())
            
            self.tree.insert("", tk.END, values=(task.title, task.priority, due_date, status), tags=tags)
        
        # Configure tag colors
        self.tree.tag_configure("completed", foreground="#888888")
        self.tree.tag_configure("high", foreground="#ff6b6b")
        self.tree.tag_configure("medium", foreground="#4ecdc4")
        self.tree.tag_configure("low", foreground="#a8e6cf")
    
    def get_selected_task_index(self):
        """Get the index of the selected task"""
        selection = self.tree.selection()
        if not selection:
            return None
        
        item = selection[0]
        index = self.tree.index(item)
        return index
    
    def edit_selected_task(self):
        """Edit the selected task"""
        index = self.get_selected_task_index()
        if index is None:
            messagebox.showwarning("No Selection", "Please select a task to edit.")
            return
        
        task = self.assistant.tasks[index]
        self.open_edit_dialog(index, task)
    
    def open_edit_dialog(self, index, task):
        """Open dialog to edit a task"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Task")
        dialog.geometry("400x300")
        dialog.configure(bg=self.bg_color)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Title
        tk.Label(dialog, text="Title:", bg=self.bg_color, fg=self.fg_color).pack(anchor=tk.W, padx=10, pady=(10, 0))
        title_entry = tk.Entry(dialog, width=50, bg=self.entry_bg, fg=self.fg_color)
        title_entry.pack(padx=10, pady=5)
        title_entry.insert(0, task.title)
        
        # Description
        tk.Label(dialog, text="Description (optional):", bg=self.bg_color, fg=self.fg_color).pack(anchor=tk.W, padx=10)
        desc_text = tk.Text(dialog, height=4, width=50, bg=self.entry_bg, fg=self.fg_color)
        desc_text.pack(padx=10, pady=5)
        desc_text.insert("1.0", task.description)
        
        # Priority
        tk.Label(dialog, text="Priority:", bg=self.bg_color, fg=self.fg_color).pack(anchor=tk.W, padx=10)
        priority_var = tk.StringVar(value=task.priority)
        priority_frame = tk.Frame(dialog, bg=self.bg_color)
        priority_frame.pack(padx=10, pady=5)
        for priority in ["Low", "Medium", "High"]:
            tk.Radiobutton(
                priority_frame, 
                text=priority, 
                variable=priority_var, 
                value=priority,
                bg=self.bg_color,
                fg=self.fg_color,
                selectcolor=self.entry_bg
            ).pack(side=tk.LEFT, padx=10)
        
        # Due date
        tk.Label(dialog, text="Due Date (YYYY-MM-DD):", bg=self.bg_color, fg=self.fg_color).pack(anchor=tk.W, padx=10)
        date_entry = tk.Entry(dialog, width=20, bg=self.entry_bg, fg=self.fg_color)
        date_entry.pack(padx=10, pady=5)
        if task.due_date:
            # Extract date part if time is included
            date_part = task.due_date.split()[0] if " " in task.due_date else task.due_date
            date_entry.insert(0, date_part)
        
        # Buttons
        btn_frame = tk.Frame(dialog, bg=self.bg_color)
        btn_frame.pack(pady=10)
        
        def save_changes():
            title = title_entry.get().strip()
            if not title:
                messagebox.showwarning("Invalid Input", "Title cannot be empty.")
                return
            
            description = desc_text.get("1.0", tk.END).strip()
            priority = priority_var.get()
            due_date = date_entry.get().strip()
            
            # Validate date format if provided
            if due_date:
                try:
                    datetime.strptime(due_date, "%Y-%m-%d")
                except ValueError:
                    messagebox.showerror("Invalid Date", "Please enter date in YYYY-MM-DD format.")
                    return
            
            updated_task = Task(title, description, priority, due_date, task.completed)
            self.assistant.update_task(index, updated_task)
            self.refresh_task_list()
            dialog.destroy()
            messagebox.showinfo("Success", "Task updated successfully!")
        
        tk.Button(
            btn_frame, 
            text="Save", 
            command=save_changes,
            bg=self.button_bg,
            fg=self.button_fg
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame, 
            text="Cancel", 
            command=dialog.destroy,
            bg=self.button_bg,
            fg=self.button_fg
        ).pack(side=tk.LEFT, padx=5)
    
    def delete_selected_task(self):
        """Delete the selected task"""
        index = self.get_selected_task_index()
        if index is None:
            messagebox.showwarning("No Selection", "Please select a task to delete.")
            return
        
        task = self.assistant.tasks[index]
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{task.title}'?"):
            self.assistant.delete_task(index)
            self.refresh_task_list()
    
    def toggle_selected_task(self):
        """Toggle completion status of selected task"""
        index = self.get_selected_task_index()
        if index is None:
            messagebox.showwarning("No Selection", "Please select a task to toggle.")
            return
        
        self.assistant.toggle_complete(index)
        self.refresh_task_list()
    
    def show_suggestions(self):
        """Show AI-powered task suggestions"""
        suggestions = [
            "Review your high-priority tasks first",
            "Schedule time blocks for focused work",
            "Break large tasks into smaller subtasks",
            "Set specific deadlines for important tasks",
            "Review completed tasks to track progress",
            "Delegate tasks when possible",
            "Take short breaks between tasks to maintain focus",
            "Prioritize tasks that have dependencies",
            "Consider using the Eisenhower Matrix for prioritization",
            "Review your task list at the start and end of each day"
        ]
        
        suggestion = random.choice(suggestions)
        messagebox.showinfo("AI Suggestion", f"💡 {suggestion}")

if __name__ == "__main__":
    root = tk.Tk()
    app = TaskAssistantGUI(root)
    root.mainloop()