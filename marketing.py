import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
import hashlib
import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import random
import string

# Database setup
def init_db():
    conn = sqlite3.connect('crm.db')
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL,
        email TEXT,
        full_name TEXT
    )''')
    
    # Contacts table
    c.execute('''CREATE TABLE IF NOT EXISTS contacts (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT,
        company TEXT,
        segment TEXT,
        status TEXT DEFAULT 'Active',
        created_date TEXT
    )''')
    
    # Campaigns table
    c.execute('''CREATE TABLE IF NOT EXISTS campaigns (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT,
        status TEXT DEFAULT 'Draft',
        start_date TEXT,
        end_date TEXT,
        created_by INTEGER,
        FOREIGN KEY (created_by) REFERENCES users(id)
    )''')
    
    # Projects table
    c.execute('''CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT,
        status TEXT DEFAULT 'Not Started',
        start_date TEXT,
        end_date TEXT,
        assigned_to INTEGER,
        created_by INTEGER,
        FOREIGN KEY (assigned_to) REFERENCES users(id),
        FOREIGN KEY (created_by) REFERENCES users(id)
    )''')
    
    # Tasks table
    c.execute('''CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        description TEXT,
        status TEXT DEFAULT 'Pending',
        due_date TEXT,
        assigned_to INTEGER,
        created_by INTEGER,
        project_id INTEGER,
        FOREIGN KEY (assigned_to) REFERENCES users(id),
        FOREIGN KEY (created_by) REFERENCES users(id),
        FOREIGN KEY (project_id) REFERENCES projects(id)
    )''')
    
    # Email templates
    c.execute('''CREATE TABLE IF NOT EXISTS email_templates (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        subject TEXT NOT NULL,
        body TEXT NOT NULL,
        created_by INTEGER,
        FOREIGN KEY (created_by) REFERENCES users(id)
    )''')
    
    # Insert default admin user if not exists
    c.execute("SELECT * FROM users WHERE username='admin'")
    if not c.fetchone():
        hashed_pw = hashlib.sha256("admin123".encode()).hexdigest()
        c.execute("INSERT INTO users (username, password, role, email, full_name) VALUES (?, ?, ?, ?, ?)",
                  ("admin", hashed_pw, "Admin", "admin@crm.com", "System Administrator"))
    
    conn.commit()
    conn.close()

# Authentication functions
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def authenticate_user(username, password):
    conn = sqlite3.connect('crm.db')
    c = conn.cursor()
    hashed_pw = hash_password(password)
    c.execute("SELECT id, username, role, full_name FROM users WHERE username=? AND password=?", (username, hashed_pw))
    user = c.fetchone()
    conn.close()
    return user

# Main CRM Application
class CRMApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Marketing Automation CRM")
        self.root.geometry("1000x700")
        self.root.resizable(True, True)
        
        # Current user info
        self.current_user = None
        self.current_user_id = None
        self.current_role = None
        
        # Create login screen
        self.create_login_screen()
        
    def create_login_screen(self):
        # Clear any existing widgets
        for widget in self.root.winfo_children():
            widget.destroy()
            
        # Login frame
        login_frame = ttk.Frame(self.root, padding="20")
        login_frame.pack(expand=True)
        
        ttk.Label(login_frame, text="Marketing Automation CRM", font=("Arial", 18, "bold")).grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        ttk.Label(login_frame, text="Username:").grid(row=1, column=0, sticky="e", pady=5)
        self.username_entry = ttk.Entry(login_frame, width=30)
        self.username_entry.grid(row=1, column=1, pady=5, padx=(10, 0))
        
        ttk.Label(login_frame, text="Password:").grid(row=2, column=0, sticky="e", pady=5)
        self.password_entry = ttk.Entry(login_frame, width=30, show="*")
        self.password_entry.grid(row=2, column=1, pady=5, padx=(10, 0))
        
        ttk.Button(login_frame, text="Login", command=self.login).grid(row=3, column=0, columnspan=2, pady=20)
        
        # Bind Enter key to login
        self.root.bind('<Return>', lambda event: self.login())
        
        # Focus on username field
        self.username_entry.focus()
        
    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        
        if not username or not password:
            messagebox.showerror("Error", "Please enter both username and password")
            return
            
        user = authenticate_user(username, password)
        if user:
            self.current_user_id, self.current_user, self.current_role, full_name = user
            self.create_main_interface()
        else:
            messagebox.showerror("Error", "Invalid username or password")
            
    def create_main_interface(self):
        # Clear login screen
        for widget in self.root.winfo_children():
            widget.destroy()
            
        # Create menu bar
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Logout", command=self.logout)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)
        
        # Contacts menu
        contact_menu = tk.Menu(menubar, tearoff=0)
        contact_menu.add_command(label="View Contacts", command=self.show_contacts)
        contact_menu.add_command(label="Add Contact", command=self.add_contact)
        menubar.add_cascade(label="Contacts", menu=contact_menu)
        
        # Campaigns menu
        campaign_menu = tk.Menu(menubar, tearoff=0)
        campaign_menu.add_command(label="View Campaigns", command=self.show_campaigns)
        campaign_menu.add_command(label="Create Campaign", command=self.create_campaign)
        menubar.add_cascade(label="Campaigns", menu=campaign_menu)
        
        # Projects menu
        project_menu = tk.Menu(menubar, tearoff=0)
        project_menu.add_command(label="View Projects", command=self.show_projects)
        project_menu.add_command(label="Create Project", command=self.create_project)
        menubar.add_cascade(label="Projects", menu=project_menu)
        
        # Tasks menu
        task_menu = tk.Menu(menubar, tearoff=0)
        task_menu.add_command(label="My Tasks", command=self.show_my_tasks)
        task_menu.add_command(label="All Tasks", command=self.show_all_tasks)
        if self.current_role in ["Admin", "Manager"]:
            task_menu.add_command(label="Create Task", command=self.create_task)
        menubar.add_cascade(label="Tasks", menu=task_menu)
        
        # Email menu
        email_menu = tk.Menu(menubar, tearoff=0)
        email_menu.add_command(label="Email Templates", command=self.show_email_templates)
        email_menu.add_command(label="Send Email", command=self.send_email)
        menubar.add_cascade(label="Email", menu=email_menu)
        
        # Admin menu (only for Admin role)
        if self.current_role == "Admin":
            admin_menu = tk.Menu(menubar, tearoff=0)
            admin_menu.add_command(label="User Management", command=self.show_users)
            admin_menu.add_command(label="System Settings", command=self.show_settings)
            menubar.add_cascade(label="Admin", menu=admin_menu)
        
        # Create main dashboard
        self.create_dashboard()
        
    def create_dashboard(self):
        # Clear any existing widgets
        for widget in self.root.winfo_children():
            if not isinstance(widget, tk.Menu):
                widget.destroy()
                
        # Dashboard frame
        dashboard_frame = ttk.Frame(self.root, padding="20")
        dashboard_frame.pack(fill=tk.BOTH, expand=True)
        
        # Welcome message
        ttk.Label(dashboard_frame, text=f"Welcome, {self.current_user} ({self.current_role})", 
                  font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 20))
        
        # Stats frame
        stats_frame = ttk.Frame(dashboard_frame)
        stats_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Get stats
        contacts_count = self.get_contacts_count()
        campaigns_count = self.get_campaigns_count()
        projects_count = self.get_projects_count()
        tasks_count = self.get_tasks_count()
        
        # Create stat cards
        stat_cards = [
            ("Total Contacts", contacts_count, "#4CAF50"),
            ("Active Campaigns", campaigns_count, "#2196F3"),
            ("Active Projects", projects_count, "#FF9800"),
            ("Pending Tasks", tasks_count, "#F44336")
        ]
        
        for i, (label, value, color) in enumerate(stat_cards):
            card = ttk.Frame(stats_frame, relief="groove", borderwidth=1)
            card.grid(row=0, column=i, padx=10, sticky="ew")
            card.grid_columnconfigure(0, weight=1)
            
            ttk.Label(card, text=label, font=("Arial", 10)).pack(pady=(10, 0))
            ttk.Label(card, text=str(value), font=("Arial", 16, "bold"), foreground=color).pack(pady=(0, 10))
            
        stats_frame.grid_columnconfigure((0,1,2,3), weight=1)
        
        # Recent activities
        ttk.Label(dashboard_frame, text="Recent Activities", font=("Arial", 12, "bold")).pack(anchor="w", pady=(20, 10))
        
        activity_frame = ttk.Frame(dashboard_frame)
        activity_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create treeview for activities
        columns = ("Type", "Description", "Date", "Status")
        self.activity_tree = ttk.Treeview(activity_frame, columns=columns, show="headings", height=8)
        
        for col in columns:
            self.activity_tree.heading(col, text=col)
            self.activity_tree.column(col, width=150)
            
        # Add sample activities
        activities = [
            ("Project", "Website Redesign", "2023-05-15", "In Progress"),
            ("Campaign", "Summer Sale", "2023-05-10", "Active"),
            ("Task", "Follow up with Acme Corp", "2023-05-18", "Pending"),
            ("Contact", "New lead from webinar", "2023-05-17", "Qualified")
        ]
        
        for activity in activities:
            self.activity_tree.insert("", "end", values=activity)
            
        self.activity_tree.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Quick actions
        actions_frame = ttk.Frame(dashboard_frame)
        actions_frame.pack(fill=tk.X, pady=(10, 0))
        
        quick_actions = [
            ("Add Contact", self.add_contact),
            ("Create Campaign", self.create_campaign),
            ("Create Project", self.create_project),
            ("Create Task", self.create_task)
        ]
        
        for i, (text, command) in enumerate(quick_actions):
            if text == "Create Task" and self.current_role not in ["Admin", "Manager"]:
                continue
            btn = ttk.Button(actions_frame, text=text, command=command)
            btn.grid(row=0, column=i, padx=5)
            
        actions_frame.grid_columnconfigure((0,1,2,3), weight=1)
        
    def logout(self):
        self.current_user = None
        self.current_user_id = None
        self.current_role = None
        self.create_login_screen()
        
    # Helper methods for stats
    def get_contacts_count(self):
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM contacts")
        count = c.fetchone()[0]
        conn.close()
        return count
        
    def get_campaigns_count(self):
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM campaigns WHERE status='Active'")
        count = c.fetchone()[0]
        conn.close()
        return count
        
    def get_projects_count(self):
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM projects WHERE status IN ('In Progress', 'Not Started')")
        count = c.fetchone()[0]
        conn.close()
        return count
        
    def get_tasks_count(self):
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM tasks WHERE status='Pending'")
        count = c.fetchone()[0]
        conn.close()
        return count
        
    # Contact management
    def show_contacts(self):
        # Clear current view
        for widget in self.root.winfo_children():
            if not isinstance(widget, tk.Menu):
                widget.destroy()
                
        contacts_frame = ttk.Frame(self.root, padding="20")
        contacts_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(contacts_frame, text="Contact Management", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 15))
        
        # Search and filter
        filter_frame = ttk.Frame(contacts_frame)
        filter_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(filter_frame, text="Search:").pack(side=tk.LEFT)
        search_var = tk.StringVar()
        search_entry = ttk.Entry(filter_frame, textvariable=search_var, width=30)
        search_entry.pack(side=tk.LEFT, padx=(5, 20))
        
        ttk.Label(filter_frame, text="Segment:").pack(side=tk.LEFT)
        segment_var = tk.StringVar()
        segment_combo = ttk.Combobox(filter_frame, textvariable=segment_var, values=["All", "Lead", "Customer", "Partner"], width=15)
        segment_combo.set("All")
        segment_combo.pack(side=tk.LEFT, padx=(5, 20))
        
        ttk.Button(filter_frame, text="Add Contact", command=self.add_contact).pack(side=tk.RIGHT)
        
        # Contacts table
        columns = ("ID", "Name", "Email", "Phone", "Company", "Segment", "Status")
        self.contacts_tree = ttk.Treeview(contacts_frame, columns=columns, show="headings")
        
        for col in columns:
            self.contacts_tree.heading(col, text=col)
            if col == "ID":
                self.contacts_tree.column(col, width=50)
            elif col in ["Name", "Email"]:
                self.contacts_tree.column(col, width=150)
            else:
                self.contacts_tree.column(col, width=100)
                
        # Load contacts
        self.load_contacts()
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(contacts_frame, orient=tk.VERTICAL, command=self.contacts_tree.yview)
        self.contacts_tree.configure(yscroll=scrollbar.set)
        
        self.contacts_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind double click to edit
        self.contacts_tree.bind("<Double-1>", self.edit_contact)
        
    def load_contacts(self):
        # Clear existing items
        for item in self.contacts_tree.get_children():
            self.contacts_tree.delete(item)
            
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT id, name, email, phone, company, segment, status FROM contacts ORDER BY name")
        contacts = c.fetchall()
        conn.close()
        
        for contact in contacts:
            self.contacts_tree.insert("", "end", values=contact)
            
    def add_contact(self):
        contact_window = tk.Toplevel(self.root)
        contact_window.title("Add New Contact")
        contact_window.geometry("400x400")
        contact_window.resizable(False, False)
        contact_window.transient(self.root)
        contact_window.grab_set()
        
        # Form fields
        fields = [
            ("Name:", "name"),
            ("Email:", "email"),
            ("Phone:", "phone"),
            ("Company:", "company")
        ]
        
        entries = {}
        for i, (label, field) in enumerate(fields):
            ttk.Label(contact_window, text=label).grid(row=i, column=0, sticky="w", padx=20, pady=10)
            entry = ttk.Entry(contact_window, width=30)
            entry.grid(row=i, column=1, padx=10, pady=10)
            entries[field] = entry
            
        # Segment dropdown
        ttk.Label(contact_window, text="Segment:").grid(row=4, column=0, sticky="w", padx=20, pady=10)
        segment_var = tk.StringVar()
        segment_combo = ttk.Combobox(contact_window, textvariable=segment_var, 
                                    values=["Lead", "Customer", "Partner"], width=27)
        segment_combo.grid(row=4, column=1, padx=10, pady=10)
        segment_combo.set("Lead")
        
        # Status dropdown
        ttk.Label(contact_window, text="Status:").grid(row=5, column=0, sticky="w", padx=20, pady=10)
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(contact_window, textvariable=status_var, 
                                   values=["Active", "Inactive", "Do Not Contact"], width=27)
        status_combo.grid(row=5, column=1, padx=10, pady=10)
        status_combo.set("Active")
        
        def save_contact():
            try:
                name = entries["name"].get().strip()
                email = entries["email"].get().strip()
                phone = entries["phone"].get().strip()
                company = entries["company"].get().strip()
                segment = segment_var.get()
                status = status_var.get()
                
                if not name or not email:
                    messagebox.showerror("Error", "Name and Email are required")
                    return
                    
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("""INSERT INTO contacts (name, email, phone, company, segment, status, created_date) 
                            VALUES (?, ?, ?, ?, ?, ?, ?)""",
                         (name, email, phone, company, segment, status, datetime.date.today().isoformat()))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Contact added successfully")
                contact_window.destroy()
                if hasattr(self, 'contacts_tree'):
                    self.load_contacts()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "A contact with this email already exists")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add contact: {str(e)}")
                
        ttk.Button(contact_window, text="Save Contact", command=save_contact).grid(row=6, column=0, columnspan=2, pady=20)
        
    def edit_contact(self, event):
        # Get selected contact
        selection = self.contacts_tree.selection()
        if not selection:
            return
            
        item = self.contacts_tree.item(selection[0])
        contact_id = item['values'][0]
        
        # Fetch contact details
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT * FROM contacts WHERE id=?", (contact_id,))
        contact = c.fetchone()
        conn.close()
        
        if not contact:
            return
            
        # Create edit window
        edit_window = tk.Toplevel(self.root)
        edit_window.title("Edit Contact")
        edit_window.geometry("400x400")
        edit_window.resizable(False, False)
        edit_window.transient(self.root)
        edit_window.grab_set()
        
        # Form fields
        fields = [
            ("Name:", "name", contact[1]),
            ("Email:", "email", contact[2]),
            ("Phone:", "phone", contact[3]),
            ("Company:", "company", contact[4])
        ]
        
        entries = {}
        for i, (label, field, value) in enumerate(fields):
            ttk.Label(edit_window, text=label).grid(row=i, column=0, sticky="w", padx=20, pady=10)
            entry = ttk.Entry(edit_window, width=30)
            entry.insert(0, value)
            entry.grid(row=i, column=1, padx=10, pady=10)
            entries[field] = entry
            
        # Segment dropdown
        ttk.Label(edit_window, text="Segment:").grid(row=4, column=0, sticky="w", padx=20, pady=10)
        segment_var = tk.StringVar()
        segment_combo = ttk.Combobox(edit_window, textvariable=segment_var, 
                                    values=["Lead", "Customer", "Partner"], width=27)
        segment_combo.set(contact[5])
        segment_combo.grid(row=4, column=1, padx=10, pady=10)
        
        # Status dropdown
        ttk.Label(edit_window, text="Status:").grid(row=5, column=0, sticky="w", padx=20, pady=10)
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(edit_window, textvariable=status_var, 
                                   values=["Active", "Inactive", "Do Not Contact"], width=27)
        status_combo.set(contact[6])
        status_combo.grid(row=5, column=1, padx=10, pady=10)
        
        def update_contact():
            try:
                name = entries["name"].get().strip()
                email = entries["email"].get().strip()
                phone = entries["phone"].get().strip()
                company = entries["company"].get().strip()
                segment = segment_var.get()
                status = status_var.get()
                
                if not name or not email:
                    messagebox.showerror("Error", "Name and Email are required")
                    return
                    
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("""UPDATE contacts SET name=?, email=?, phone=?, company=?, segment=?, status=? 
                            WHERE id=?""",
                         (name, email, phone, company, segment, status, contact_id))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Contact updated successfully")
                edit_window.destroy()
                self.load_contacts()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "A contact with this email already exists")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update contact: {str(e)}")
                
        ttk.Button(edit_window, text="Update Contact", command=update_contact).grid(row=6, column=0, columnspan=2, pady=20)
        
    # Campaign management
    def show_campaigns(self):
        # Clear current view
        for widget in self.root.winfo_children():
            if not isinstance(widget, tk.Menu):
                widget.destroy()
                
        campaigns_frame = ttk.Frame(self.root, padding="20")
        campaigns_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(campaigns_frame, text="Campaign Management", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 15))
        
        # Campaigns table
        columns = ("ID", "Name", "Description", "Status", "Start Date", "End Date", "Created By")
        self.campaigns_tree = ttk.Treeview(campaigns_frame, columns=columns, show="headings")
        
        for col in columns:
            self.campaigns_tree.heading(col, text=col)
            if col == "ID":
                self.campaigns_tree.column(col, width=50)
            elif col in ["Name", "Description"]:
                self.campaigns_tree.column(col, width=150)
            else:
                self.campaigns_tree.column(col, width=100)
                
        # Load campaigns
        self.load_campaigns()
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(campaigns_frame, orient=tk.VERTICAL, command=self.campaigns_tree.yview)
        self.campaigns_tree.configure(yscroll=scrollbar.set)
        
        self.campaigns_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Buttons
        button_frame = ttk.Frame(campaigns_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(button_frame, text="Create Campaign", command=self.create_campaign).pack(side=tk.LEFT)
        ttk.Button(button_frame, text="Edit Campaign", command=self.edit_campaign).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(button_frame, text="Delete Campaign", command=self.delete_campaign).pack(side=tk.LEFT, padx=(10, 0))
        
    def load_campaigns(self):
        # Clear existing items
        for item in self.campaigns_tree.get_children():
            self.campaigns_tree.delete(item)
            
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("""SELECT c.id, c.name, c.description, c.status, c.start_date, c.end_date, u.username 
                    FROM campaigns c 
                    JOIN users u ON c.created_by = u.id 
                    ORDER BY c.start_date DESC""")
        campaigns = c.fetchall()
        conn.close()
        
        for campaign in campaigns:
            self.campaigns_tree.insert("", "end", values=campaign)
            
    def create_campaign(self):
        campaign_window = tk.Toplevel(self.root)
        campaign_window.title("Create New Campaign")
        campaign_window.geometry("500x400")
        campaign_window.resizable(False, False)
        campaign_window.transient(self.root)
        campaign_window.grab_set()
        
        # Form fields
        ttk.Label(campaign_window, text="Campaign Name:").grid(row=0, column=0, sticky="w", padx=20, pady=10)
        name_entry = ttk.Entry(campaign_window, width=40)
        name_entry.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(campaign_window, text="Description:").grid(row=1, column=0, sticky="nw", padx=20, pady=10)
        desc_text = tk.Text(campaign_window, width=40, height=5)
        desc_text.grid(row=1, column=1, padx=10, pady=10)
        
        ttk.Label(campaign_window, text="Status:").grid(row=2, column=0, sticky="w", padx=20, pady=10)
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(campaign_window, textvariable=status_var, 
                                   values=["Draft", "Active", "Completed", "Cancelled"], width=37)
        status_combo.set("Draft")
        status_combo.grid(row=2, column=1, padx=10, pady=10)
        
        ttk.Label(campaign_window, text="Start Date (YYYY-MM-DD):").grid(row=3, column=0, sticky="w", padx=20, pady=10)
        start_entry = ttk.Entry(campaign_window, width=40)
        start_entry.grid(row=3, column=1, padx=10, pady=10)
        start_entry.insert(0, datetime.date.today().isoformat())
        
        ttk.Label(campaign_window, text="End Date (YYYY-MM-DD):").grid(row=4, column=0, sticky="w", padx=20, pady=10)
        end_entry = ttk.Entry(campaign_window, width=40)
        end_entry.grid(row=4, column=1, padx=10, pady=10)
        
        def save_campaign():
            try:
                name = name_entry.get().strip()
                description = desc_text.get("1.0", tk.END).strip()
                status = status_var.get()
                start_date = start_entry.get().strip()
                end_date = end_entry.get().strip()
                
                if not name:
                    messagebox.showerror("Error", "Campaign name is required")
                    return
                    
                # Validate dates
                try:
                    if start_date:
                        datetime.datetime.strptime(start_date, '%Y-%m-%d')
                    if end_date:
                        datetime.datetime.strptime(end_date, '%Y-%m-%d')
                except ValueError:
                    messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD")
                    return
                    
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("""INSERT INTO campaigns (name, description, status, start_date, end_date, created_by) 
                            VALUES (?, ?, ?, ?, ?, ?)""",
                         (name, description, status, start_date, end_date, self.current_user_id))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Campaign created successfully")
                campaign_window.destroy()
                if hasattr(self, 'campaigns_tree'):
                    self.load_campaigns()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create campaign: {str(e)}")
                
        ttk.Button(campaign_window, text="Save Campaign", command=save_campaign).grid(row=5, column=0, columnspan=2, pady=20)
        
    def edit_campaign(self):
        # Get selected campaign
        selection = self.campaigns_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a campaign to edit")
            return
            
        item = self.campaigns_tree.item(selection[0])
        campaign_id = item['values'][0]
        
        # Fetch campaign details
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT * FROM campaigns WHERE id=?", (campaign_id,))
        campaign = c.fetchone()
        conn.close()
        
        if not campaign:
            return
            
        # Create edit window
        edit_window = tk.Toplevel(self.root)
        edit_window.title("Edit Campaign")
        edit_window.geometry("500x400")
        edit_window.resizable(False, False)
        edit_window.transient(self.root)
        edit_window.grab_set()
        
        # Form fields
        ttk.Label(edit_window, text="Campaign Name:").grid(row=0, column=0, sticky="w", padx=20, pady=10)
        name_entry = ttk.Entry(edit_window, width=40)
        name_entry.insert(0, campaign[1])
        name_entry.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="Description:").grid(row=1, column=0, sticky="nw", padx=20, pady=10)
        desc_text = tk.Text(edit_window, width=40, height=5)
        desc_text.insert("1.0", campaign[2] or "")
        desc_text.grid(row=1, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="Status:").grid(row=2, column=0, sticky="w", padx=20, pady=10)
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(edit_window, textvariable=status_var, 
                                   values=["Draft", "Active", "Completed", "Cancelled"], width=37)
        status_combo.set(campaign[3])
        status_combo.grid(row=2, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="Start Date (YYYY-MM-DD):").grid(row=3, column=0, sticky="w", padx=20, pady=10)
        start_entry = ttk.Entry(edit_window, width=40)
        start_entry.insert(0, campaign[4] or "")
        start_entry.grid(row=3, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="End Date (YYYY-MM-DD):").grid(row=4, column=0, sticky="w", padx=20, pady=10)
        end_entry = ttk.Entry(edit_window, width=40)
        end_entry.insert(0, campaign[5] or "")
        end_entry.grid(row=4, column=1, padx=10, pady=10)
        
        def update_campaign():
            try:
                name = name_entry.get().strip()
                description = desc_text.get("1.0", tk.END).strip()
                status = status_var.get()
                start_date = start_entry.get().strip()
                end_date = end_entry.get().strip()
                
                if not name:
                    messagebox.showerror("Error", "Campaign name is required")
                    return
                    
                # Validate dates
                try:
                    if start_date:
                        datetime.datetime.strptime(start_date, '%Y-%m-%d')
                    if end_date:
                        datetime.datetime.strptime(end_date, '%Y-%m-%d')
                except ValueError:
                    messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD")
                    return
                    
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("""UPDATE campaigns SET name=?, description=?, status=?, start_date=?, end_date=? 
                            WHERE id=?""",
                         (name, description, status, start_date, end_date, campaign_id))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Campaign updated successfully")
                edit_window.destroy()
                self.load_campaigns()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update campaign: {str(e)}")
                
        ttk.Button(edit_window, text="Update Campaign", command=update_campaign).grid(row=5, column=0, columnspan=2, pady=20)
        
    def delete_campaign(self):
        selection = self.campaigns_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a campaign to delete")
            return
            
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this campaign?"):
            item = self.campaigns_tree.item(selection[0])
            campaign_id = item['values'][0]
            
            try:
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("DELETE FROM campaigns WHERE id=?", (campaign_id,))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Campaign deleted successfully")
                self.load_campaigns()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete campaign: {str(e)}")
                
    # Project management
    def show_projects(self):
        # Clear current view
        for widget in self.root.winfo_children():
            if not isinstance(widget, tk.Menu):
                widget.destroy()
                
        projects_frame = ttk.Frame(self.root, padding="20")
        projects_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(projects_frame, text="Project Management", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 15))
        
        # Projects table
        columns = ("ID", "Name", "Description", "Status", "Start Date", "End Date", "Assigned To", "Created By")
        self.projects_tree = ttk.Treeview(projects_frame, columns=columns, show="headings")
        
        for col in columns:
            self.projects_tree.heading(col, text=col)
            if col == "ID":
                self.projects_tree.column(col, width=50)
            elif col in ["Name", "Description"]:
                self.projects_tree.column(col, width=150)
            else:
                self.projects_tree.column(col, width=100)
                
        # Load projects
        self.load_projects()
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(projects_frame, orient=tk.VERTICAL, command=self.projects_tree.yview)
        self.projects_tree.configure(yscroll=scrollbar.set)
        
        self.projects_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Buttons
        button_frame = ttk.Frame(projects_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(button_frame, text="Create Project", command=self.create_project).pack(side=tk.LEFT)
        ttk.Button(button_frame, text="Edit Project", command=self.edit_project).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(button_frame, text="Delete Project", command=self.delete_project).pack(side=tk.LEFT, padx=(10, 0))
        
    def load_projects(self):
        # Clear existing items
        for item in self.projects_tree.get_children():
            self.projects_tree.delete(item)
            
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("""SELECT p.id, p.name, p.description, p.status, p.start_date, p.end_date, 
                    u1.username, u2.username 
                    FROM projects p 
                    LEFT JOIN users u1 ON p.assigned_to = u1.id 
                    LEFT JOIN users u2 ON p.created_by = u2.id 
                    ORDER BY p.start_date DESC""")
        projects = c.fetchall()
        conn.close()
        
        for project in projects:
            # Replace None with "Unassigned"
            project_list = list(project)
            if project_list[6] is None:
                project_list[6] = "Unassigned"
            self.projects_tree.insert("", "end", values=project_list)
            
    def create_project(self):
        project_window = tk.Toplevel(self.root)
        project_window.title("Create New Project")
        project_window.geometry("500x450")
        project_window.resizable(False, False)
        project_window.transient(self.root)
        project_window.grab_set()
        
        # Form fields
        ttk.Label(project_window, text="Project Name:").grid(row=0, column=0, sticky="w", padx=20, pady=10)
        name_entry = ttk.Entry(project_window, width=40)
        name_entry.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(project_window, text="Description:").grid(row=1, column=0, sticky="nw", padx=20, pady=10)
        desc_text = tk.Text(project_window, width=40, height=5)
        desc_text.grid(row=1, column=1, padx=10, pady=10)
        
        ttk.Label(project_window, text="Status:").grid(row=2, column=0, sticky="w", padx=20, pady=10)
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(project_window, textvariable=status_var, 
                                   values=["Not Started", "In Progress", "Completed", "On Hold", "Cancelled"], width=37)
        status_combo.set("Not Started")
        status_combo.grid(row=2, column=1, padx=10, pady=10)
        
        ttk.Label(project_window, text="Start Date (YYYY-MM-DD):").grid(row=3, column=0, sticky="w", padx=20, pady=10)
        start_entry = ttk.Entry(project_window, width=40)
        start_entry.grid(row=3, column=1, padx=10, pady=10)
        start_entry.insert(0, datetime.date.today().isoformat())
        
        ttk.Label(project_window, text="End Date (YYYY-MM-DD):").grid(row=4, column=0, sticky="w", padx=20, pady=10)
        end_entry = ttk.Entry(project_window, width=40)
        end_entry.grid(row=4, column=1, padx=10, pady=10)
        
        # Get users for assignment
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT id, username, full_name FROM users")
        users = c.fetchall()
        conn.close()
        
        user_options = ["Unassigned"] + [f"{user[1]} ({user[2]})" for user in users]
        user_ids = [None] + [user[0] for user in users]
        
        ttk.Label(project_window, text="Assign To:").grid(row=5, column=0, sticky="w", padx=20, pady=10)
        assign_var = tk.StringVar()
        assign_combo = ttk.Combobox(project_window, textvariable=assign_var, values=user_options, width=37)
        assign_combo.set("Unassigned")
        assign_combo.grid(row=5, column=1, padx=10, pady=10)
        
        def save_project():
            try:
                name = name_entry.get().strip()
                description = desc_text.get("1.0", tk.END).strip()
                status = status_var.get()
                start_date = start_entry.get().strip()
                end_date = end_entry.get().strip()
                
                # Get assigned user ID
                selected_user = assign_var.get()
                assigned_id = None
                if selected_user != "Unassigned":
                    idx = user_options.index(selected_user)
                    assigned_id = user_ids[idx]
                
                if not name:
                    messagebox.showerror("Error", "Project name is required")
                    return
                    
                # Validate dates
                try:
                    if start_date:
                        datetime.datetime.strptime(start_date, '%Y-%m-%d')
                    if end_date:
                        datetime.datetime.strptime(end_date, '%Y-%m-%d')
                except ValueError:
                    messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD")
                    return
                    
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("""INSERT INTO projects (name, description, status, start_date, end_date, assigned_to, created_by) 
                            VALUES (?, ?, ?, ?, ?, ?, ?)""",
                         (name, description, status, start_date, end_date, assigned_id, self.current_user_id))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Project created successfully")
                project_window.destroy()
                if hasattr(self, 'projects_tree'):
                    self.load_projects()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create project: {str(e)}")
                
        ttk.Button(project_window, text="Save Project", command=save_project).grid(row=6, column=0, columnspan=2, pady=20)
        
    def edit_project(self):
        # Get selected project
        selection = self.projects_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a project to edit")
            return
            
        item = self.projects_tree.item(selection[0])
        project_id = item['values'][0]
        
        # Fetch project details
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT * FROM projects WHERE id=?", (project_id,))
        project = c.fetchone()
        conn.close()
        
        if not project:
            return
            
        # Create edit window
        edit_window = tk.Toplevel(self.root)
        edit_window.title("Edit Project")
        edit_window.geometry("500x450")
        edit_window.resizable(False, False)
        edit_window.transient(self.root)
        edit_window.grab_set()
        
        # Form fields
        ttk.Label(edit_window, text="Project Name:").grid(row=0, column=0, sticky="w", padx=20, pady=10)
        name_entry = ttk.Entry(edit_window, width=40)
        name_entry.insert(0, project[1])
        name_entry.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="Description:").grid(row=1, column=0, sticky="nw", padx=20, pady=10)
        desc_text = tk.Text(edit_window, width=40, height=5)
        desc_text.insert("1.0", project[2] or "")
        desc_text.grid(row=1, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="Status:").grid(row=2, column=0, sticky="w", padx=20, pady=10)
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(edit_window, textvariable=status_var, 
                                   values=["Not Started", "In Progress", "Completed", "On Hold", "Cancelled"], width=37)
        status_combo.set(project[3])
        status_combo.grid(row=2, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="Start Date (YYYY-MM-DD):").grid(row=3, column=0, sticky="w", padx=20, pady=10)
        start_entry = ttk.Entry(edit_window, width=40)
        start_entry.insert(0, project[4] or "")
        start_entry.grid(row=3, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="End Date (YYYY-MM-DD):").grid(row=4, column=0, sticky="w", padx=20, pady=10)
        end_entry = ttk.Entry(edit_window, width=40)
        end_entry.insert(0, project[5] or "")
        end_entry.grid(row=4, column=1, padx=10, pady=10)
        
        # Get users for assignment
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT id, username, full_name FROM users")
        users = c.fetchall()
        conn.close()
        
        user_options = ["Unassigned"] + [f"{user[1]} ({user[2]})" for user in users]
        user_ids = [None] + [user[0] for user in users]
        
        # Set current assignment
        current_assign = "Unassigned"
        if project[6] is not None:
            for i, user_id in enumerate(user_ids):
                if user_id == project[6]:
                    current_assign = user_options[i]
                    break
        
        ttk.Label(edit_window, text="Assign To:").grid(row=5, column=0, sticky="w", padx=20, pady=10)
        assign_var = tk.StringVar()
        assign_combo = ttk.Combobox(edit_window, textvariable=assign_var, values=user_options, width=37)
        assign_combo.set(current_assign)
        assign_combo.grid(row=5, column=1, padx=10, pady=10)
        
        def update_project():
            try:
                name = name_entry.get().strip()
                description = desc_text.get("1.0", tk.END).strip()
                status = status_var.get()
                start_date = start_entry.get().strip()
                end_date = end_entry.get().strip()
                
                # Get assigned user ID
                selected_user = assign_var.get()
                assigned_id = None
                if selected_user != "Unassigned":
                    idx = user_options.index(selected_user)
                    assigned_id = user_ids[idx]
                
                if not name:
                    messagebox.showerror("Error", "Project name is required")
                    return
                    
                # Validate dates
                try:
                    if start_date:
                        datetime.datetime.strptime(start_date, '%Y-%m-%d')
                    if end_date:
                        datetime.datetime.strptime(end_date, '%Y-%m-%d')
                except ValueError:
                    messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD")
                    return
                    
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("""UPDATE projects SET name=?, description=?, status=?, start_date=?, end_date=?, assigned_to=? 
                            WHERE id=?""",
                         (name, description, status, start_date, end_date, assigned_id, project_id))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Project updated successfully")
                edit_window.destroy()
                self.load_projects()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update project: {str(e)}")
                
        ttk.Button(edit_window, text="Update Project", command=update_project).grid(row=6, column=0, columnspan=2, pady=20)
        
    def delete_project(self):
        selection = self.projects_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a project to delete")
            return
            
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this project?"):
            item = self.projects_tree.item(selection[0])
            project_id = item['values'][0]
            
            try:
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("DELETE FROM projects WHERE id=?", (project_id,))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Project deleted successfully")
                self.load_projects()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete project: {str(e)}")
                
    # Task management
    def show_my_tasks(self):
        self.show_tasks("my")
        
    def show_all_tasks(self):
        self.show_tasks("all")
        
    def show_tasks(self, scope):
        # Clear current view
        for widget in self.root.winfo_children():
            if not isinstance(widget, tk.Menu):
                widget.destroy()
                
        tasks_frame = ttk.Frame(self.root, padding="20")
        tasks_frame.pack(fill=tk.BOTH, expand=True)
        
        title = "My Tasks" if scope == "my" else "All Tasks"
        ttk.Label(tasks_frame, text=title, font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 15))
        
        # Tasks table
        columns = ("ID", "Title", "Description", "Status", "Due Date", "Assigned To", "Created By", "Project")
        self.tasks_tree = ttk.Treeview(tasks_frame, columns=columns, show="headings")
        
        for col in columns:
            self.tasks_tree.heading(col, text=col)
            if col == "ID":
                self.tasks_tree.column(col, width=50)
            elif col in ["Title", "Description"]:
                self.tasks_tree.column(col, width=150)
            else:
                self.tasks_tree.column(col, width=100)
                
        # Load tasks
        self.load_tasks(scope)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tasks_frame, orient=tk.VERTICAL, command=self.tasks_tree.yview)
        self.tasks_tree.configure(yscroll=scrollbar.set)
        
        self.tasks_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Buttons
        button_frame = ttk.Frame(tasks_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        if self.current_role in ["Admin", "Manager"]:
            ttk.Button(button_frame, text="Create Task", command=self.create_task).pack(side=tk.LEFT)
            
        ttk.Button(button_frame, text="Edit Task", command=self.edit_task).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(button_frame, text="Delete Task", command=self.delete_task).pack(side=tk.LEFT, padx=(10, 0))
        
        if scope == "my":
            ttk.Button(button_frame, text="Mark as Complete", command=self.mark_task_complete).pack(side=tk.RIGHT)
        
    def load_tasks(self, scope):
        # Clear existing items
        for item in self.tasks_tree.get_children():
            self.tasks_tree.delete(item)
            
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        
        if scope == "my":
            c.execute("""SELECT t.id, t.title, t.description, t.status, t.due_date, 
                        u1.username, u2.username, p.name 
                        FROM tasks t 
                        LEFT JOIN users u1 ON t.assigned_to = u1.id 
                        LEFT JOIN users u2 ON t.created_by = u2.id 
                        LEFT JOIN projects p ON t.project_id = p.id 
                        WHERE t.assigned_to = ? 
                        ORDER BY t.due_date""", (self.current_user_id,))
        else:
            c.execute("""SELECT t.id, t.title, t.description, t.status, t.due_date, 
                        u1.username, u2.username, p.name 
                        FROM tasks t 
                        LEFT JOIN users u1 ON t.assigned_to = u1.id 
                        LEFT JOIN users u2 ON t.created_by = u2.id 
                        LEFT JOIN projects p ON t.project_id = p.id 
                        ORDER BY t.due_date""")
                        
        tasks = c.fetchall()
        conn.close()
        
        for task in tasks:
            # Replace None with appropriate values
            task_list = list(task)
            if task_list[5] is None:
                task_list[5] = "Unassigned"
            if task_list[7] is None:
                task_list[7] = "No Project"
            self.tasks_tree.insert("", "end", values=task_list)
            
    def create_task(self):
        task_window = tk.Toplevel(self.root)
        task_window.title("Create New Task")
        task_window.geometry("500x500")
        task_window.resizable(False, False)
        task_window.transient(self.root)
        task_window.grab_set()
        
        # Form fields
        ttk.Label(task_window, text="Task Title:").grid(row=0, column=0, sticky="w", padx=20, pady=10)
        title_entry = ttk.Entry(task_window, width=40)
        title_entry.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(task_window, text="Description:").grid(row=1, column=0, sticky="nw", padx=20, pady=10)
        desc_text = tk.Text(task_window, width=40, height=5)
        desc_text.grid(row=1, column=1, padx=10, pady=10)
        
        ttk.Label(task_window, text="Status:").grid(row=2, column=0, sticky="w", padx=20, pady=10)
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(task_window, textvariable=status_var, 
                                   values=["Pending", "In Progress", "Completed", "Cancelled"], width=37)
        status_combo.set("Pending")
        status_combo.grid(row=2, column=1, padx=10, pady=10)
        
        ttk.Label(task_window, text="Due Date (YYYY-MM-DD):").grid(row=3, column=0, sticky="w", padx=20, pady=10)
        due_entry = ttk.Entry(task_window, width=40)
        due_entry.grid(row=3, column=1, padx=10, pady=10)
        
        # Get users for assignment
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT id, username, full_name FROM users")
        users = c.fetchall()
        conn.close()
        
        user_options = ["Unassigned"] + [f"{user[1]} ({user[2]})" for user in users]
        user_ids = [None] + [user[0] for user in users]
        
        ttk.Label(task_window, text="Assign To:").grid(row=4, column=0, sticky="w", padx=20, pady=10)
        assign_var = tk.StringVar()
        assign_combo = ttk.Combobox(task_window, textvariable=assign_var, values=user_options, width=37)
        assign_combo.set(f"{self.current_user} ({self.current_user})")  # Default to current user
        assign_combo.grid(row=4, column=1, padx=10, pady=10)
        
        # Get projects for association
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT id, name FROM projects")
        projects = c.fetchall()
        conn.close()
        
        project_options = ["No Project"] + [project[1] for project in projects]
        project_ids = [None] + [project[0] for project in projects]
        
        ttk.Label(task_window, text="Project:").grid(row=5, column=0, sticky="w", padx=20, pady=10)
        project_var = tk.StringVar()
        project_combo = ttk.Combobox(task_window, textvariable=project_var, values=project_options, width=37)
        project_combo.set("No Project")
        project_combo.grid(row=5, column=1, padx=10, pady=10)
        
        def save_task():
            try:
                title = title_entry.get().strip()
                description = desc_text.get("1.0", tk.END).strip()
                status = status_var.get()
                due_date = due_entry.get().strip()
                
                # Get assigned user ID
                selected_user = assign_var.get()
                assigned_id = None
                if selected_user != "Unassigned":
                    idx = user_options.index(selected_user)
                    assigned_id = user_ids[idx]
                
                # Get project ID
                selected_project = project_var.get()
                project_id = None
                if selected_project != "No Project":
                    idx = project_options.index(selected_project)
                    project_id = project_ids[idx]
                
                if not title:
                    messagebox.showerror("Error", "Task title is required")
                    return
                    
                # Validate date
                try:
                    if due_date:
                        datetime.datetime.strptime(due_date, '%Y-%m-%d')
                except ValueError:
                    messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD")
                    return
                    
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("""INSERT INTO tasks (title, description, status, due_date, assigned_to, created_by, project_id) 
                            VALUES (?, ?, ?, ?, ?, ?, ?)""",
                         (title, description, status, due_date, assigned_id, self.current_user_id, project_id))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Task created successfully")
                task_window.destroy()
                if hasattr(self, 'tasks_tree'):
                    self.load_tasks("all" if self.current_role in ["Admin", "Manager"] else "my")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create task: {str(e)}")
                
        ttk.Button(task_window, text="Save Task", command=save_task).grid(row=6, column=0, columnspan=2, pady=20)
        
    def edit_task(self):
        # Get selected task
        selection = self.tasks_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to edit")
            return
            
        item = self.tasks_tree.item(selection[0])
        task_id = item['values'][0]
        
        # Fetch task details
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT * FROM tasks WHERE id=?", (task_id,))
        task = c.fetchone()
        conn.close()
        
        if not task:
            return
            
        # Create edit window
        edit_window = tk.Toplevel(self.root)
        edit_window.title("Edit Task")
        edit_window.geometry("500x500")
        edit_window.resizable(False, False)
        edit_window.transient(self.root)
        edit_window.grab_set()
        
        # Form fields
        ttk.Label(edit_window, text="Task Title:").grid(row=0, column=0, sticky="w", padx=20, pady=10)
        title_entry = ttk.Entry(edit_window, width=40)
        title_entry.insert(0, task[1])
        title_entry.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="Description:").grid(row=1, column=0, sticky="nw", padx=20, pady=10)
        desc_text = tk.Text(edit_window, width=40, height=5)
        desc_text.insert("1.0", task[2] or "")
        desc_text.grid(row=1, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="Status:").grid(row=2, column=0, sticky="w", padx=20, pady=10)
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(edit_window, textvariable=status_var, 
                                   values=["Pending", "In Progress", "Completed", "Cancelled"], width=37)
        status_combo.set(task[3])
        status_combo.grid(row=2, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="Due Date (YYYY-MM-DD):").grid(row=3, column=0, sticky="w", padx=20, pady=10)
        due_entry = ttk.Entry(edit_window, width=40)
        due_entry.insert(0, task[4] or "")
        due_entry.grid(row=3, column=1, padx=10, pady=10)
        
        # Get users for assignment
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT id, username, full_name FROM users")
        users = c.fetchall()
        conn.close()
        
        user_options = ["Unassigned"] + [f"{user[1]} ({user[2]})" for user in users]
        user_ids = [None] + [user[0] for user in users]
        
        # Set current assignment
        current_assign = "Unassigned"
        if task[5] is not None:
            for i, user_id in enumerate(user_ids):
                if user_id == task[5]:
                    current_assign = user_options[i]
                    break
        
        ttk.Label(edit_window, text="Assign To:").grid(row=4, column=0, sticky="w", padx=20, pady=10)
        assign_var = tk.StringVar()
        assign_combo = ttk.Combobox(edit_window, textvariable=assign_var, values=user_options, width=37)
        assign_combo.set(current_assign)
        assign_combo.grid(row=4, column=1, padx=10, pady=10)
        
        # Get projects for association
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT id, name FROM projects")
        projects = c.fetchall()
        conn.close()
        
        project_options = ["No Project"] + [project[1] for project in projects]
        project_ids = [None] + [project[0] for project in projects]
        
        # Set current project
        current_project = "No Project"
        if task[7] is not None:
            for i, project_id in enumerate(project_ids):
                if project_id == task[7]:
                    current_project = project_options[i]
                    break
        
        ttk.Label(edit_window, text="Project:").grid(row=5, column=0, sticky="w", padx=20, pady=10)
        project_var = tk.StringVar()
        project_combo = ttk.Combobox(edit_window, textvariable=project_var, values=project_options, width=37)
        project_combo.set(current_project)
        project_combo.grid(row=5, column=1, padx=10, pady=10)
        
        def update_task():
            try:
                title = title_entry.get().strip()
                description = desc_text.get("1.0", tk.END).strip()
                status = status_var.get()
                due_date = due_entry.get().strip()
                
                # Get assigned user ID
                selected_user = assign_var.get()
                assigned_id = None
                if selected_user != "Unassigned":
                    idx = user_options.index(selected_user)
                    assigned_id = user_ids[idx]
                
                # Get project ID
                selected_project = project_var.get()
                project_id = None
                if selected_project != "No Project":
                    idx = project_options.index(selected_project)
                    project_id = project_ids[idx]
                
                if not title:
                    messagebox.showerror("Error", "Task title is required")
                    return
                    
                # Validate date
                try:
                    if due_date:
                        datetime.datetime.strptime(due_date, '%Y-%m-%d')
                except ValueError:
                    messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD")
                    return
                    
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("""UPDATE tasks SET title=?, description=?, status=?, due_date=?, assigned_to=?, project_id=? 
                            WHERE id=?""",
                         (title, description, status, due_date, assigned_id, project_id, task_id))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Task updated successfully")
                edit_window.destroy()
                self.load_tasks("all" if self.current_role in ["Admin", "Manager"] else "my")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update task: {str(e)}")
                
        ttk.Button(edit_window, text="Update Task", command=update_task).grid(row=6, column=0, columnspan=2, pady=20)
        
    def delete_task(self):
        selection = self.tasks_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to delete")
            return
            
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this task?"):
            item = self.tasks_tree.item(selection[0])
            task_id = item['values'][0]
            
            try:
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("DELETE FROM tasks WHERE id=?", (task_id,))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Task deleted successfully")
                self.load_tasks("all" if self.current_role in ["Admin", "Manager"] else "my")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete task: {str(e)}")
                
    def mark_task_complete(self):
        selection = self.tasks_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to mark as complete")
            return
            
        item = self.tasks_tree.item(selection[0])
        task_id = item['values'][0]
        
        try:
            conn = sqlite3.connect('crm.db')
            c = conn.cursor()
            c.execute("UPDATE tasks SET status='Completed' WHERE id=?", (task_id,))
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Success", "Task marked as completed")
            self.load_tasks("my")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update task: {str(e)}")
            
    # Email functionality
    def show_email_templates(self):
        # Clear current view
        for widget in self.root.winfo_children():
            if not isinstance(widget, tk.Menu):
                widget.destroy()
                
        templates_frame = ttk.Frame(self.root, padding="20")
        templates_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(templates_frame, text="Email Templates", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 15))
        
        # Templates table
        columns = ("ID", "Name", "Subject", "Created By")
        self.templates_tree = ttk.Treeview(templates_frame, columns=columns, show="headings")
        
        for col in columns:
            self.templates_tree.heading(col, text=col)
            if col == "ID":
                self.templates_tree.column(col, width=50)
            elif col == "Name":
                self.templates_tree.column(col, width=150)
            elif col == "Subject":
                self.templates_tree.column(col, width=250)
            else:
                self.templates_tree.column(col, width=100)
                
        # Load templates
        self.load_email_templates()
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(templates_frame, orient=tk.VERTICAL, command=self.templates_tree.yview)
        self.templates_tree.configure(yscroll=scrollbar.set)
        
        self.templates_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Buttons
        button_frame = ttk.Frame(templates_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(button_frame, text="Create Template", command=self.create_email_template).pack(side=tk.LEFT)
        ttk.Button(button_frame, text="Edit Template", command=self.edit_email_template).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(button_frame, text="Delete Template", command=self.delete_email_template).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(button_frame, text="Use Template", command=self.use_email_template).pack(side=tk.RIGHT)
        
    def load_email_templates(self):
        # Clear existing items
        for item in self.templates_tree.get_children():
            self.templates_tree.delete(item)
            
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("""SELECT e.id, e.name, e.subject, u.username 
                    FROM email_templates e 
                    JOIN users u ON e.created_by = u.id 
                    ORDER BY e.name""")
        templates = c.fetchall()
        conn.close()
        
        for template in templates:
            self.templates_tree.insert("", "end", values=template)
            
    def create_email_template(self):
        template_window = tk.Toplevel(self.root)
        template_window.title("Create Email Template")
        template_window.geometry("500x400")
        template_window.resizable(False, False)
        template_window.transient(self.root)
        template_window.grab_set()
        
        ttk.Label(template_window, text="Template Name:").grid(row=0, column=0, sticky="w", padx=20, pady=10)
        name_entry = ttk.Entry(template_window, width=40)
        name_entry.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(template_window, text="Subject:").grid(row=1, column=0, sticky="w", padx=20, pady=10)
        subject_entry = ttk.Entry(template_window, width=40)
        subject_entry.grid(row=1, column=1, padx=10, pady=10)
        
        ttk.Label(template_window, text="Body:").grid(row=2, column=0, sticky="nw", padx=20, pady=10)
        body_text = tk.Text(template_window, width=40, height=10)
        body_text.grid(row=2, column=1, padx=10, pady=10)
        
        def save_template():
            try:
                name = name_entry.get().strip()
                subject = subject_entry.get().strip()
                body = body_text.get("1.0", tk.END).strip()
                
                if not name or not subject or not body:
                    messagebox.showerror("Error", "All fields are required")
                    return
                    
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("""INSERT INTO email_templates (name, subject, body, created_by) 
                            VALUES (?, ?, ?, ?)""",
                         (name, subject, body, self.current_user_id))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Template created successfully")
                template_window.destroy()
                self.load_email_templates()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create template: {str(e)}")
                
        ttk.Button(template_window, text="Save Template", command=save_template).grid(row=3, column=0, columnspan=2, pady=20)
        
    def edit_email_template(self):
        # Get selected template
        selection = self.templates_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a template to edit")
            return
            
        item = self.templates_tree.item(selection[0])
        template_id = item['values'][0]
        
        # Fetch template details
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT * FROM email_templates WHERE id=?", (template_id,))
        template = c.fetchone()
        conn.close()
        
        if not template:
            return
            
        # Create edit window
        edit_window = tk.Toplevel(self.root)
        edit_window.title("Edit Email Template")
        edit_window.geometry("500x400")
        edit_window.resizable(False, False)
        edit_window.transient(self.root)
        edit_window.grab_set()
        
        ttk.Label(edit_window, text="Template Name:").grid(row=0, column=0, sticky="w", padx=20, pady=10)
        name_entry = ttk.Entry(edit_window, width=40)
        name_entry.insert(0, template[1])
        name_entry.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="Subject:").grid(row=1, column=0, sticky="w", padx=20, pady=10)
        subject_entry = ttk.Entry(edit_window, width=40)
        subject_entry.insert(0, template[2])
        subject_entry.grid(row=1, column=1, padx=10, pady=10)
        
        ttk.Label(edit_window, text="Body:").grid(row=2, column=0, sticky="nw", padx=20, pady=10)
        body_text = tk.Text(edit_window, width=40, height=10)
        body_text.insert("1.0", template[3])
        body_text.grid(row=2, column=1, padx=10, pady=10)
        
        def update_template():
            try:
                name = name_entry.get().strip()
                subject = subject_entry.get().strip()
                body = body_text.get("1.0", tk.END).strip()
                
                if not name or not subject or not body:
                    messagebox.showerror("Error", "All fields are required")
                    return
                    
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("""UPDATE email_templates SET name=?, subject=?, body=? 
                            WHERE id=?""",
                         (name, subject, body, template_id))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Template updated successfully")
                edit_window.destroy()
                self.load_email_templates()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update template: {str(e)}")
                
        ttk.Button(edit_window, text="Update Template", command=update_template).grid(row=3, column=0, columnspan=2, pady=20)
        
    def delete_email_template(self):
        selection = self.templates_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a template to delete")
            return
            
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this template?"):
            item = self.templates_tree.item(selection[0])
            template_id = item['values'][0]
            
            try:
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("DELETE FROM email_templates WHERE id=?", (template_id,))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "Template deleted successfully")
                self.load_email_templates()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete template: {str(e)}")
                
    def use_email_template(self):
        selection = self.templates_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a template to use")
            return
            
        item = self.templates_tree.item(selection[0])
        template_id = item['values'][0]
        
        # Fetch template details
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT subject, body FROM email_templates WHERE id=?", (template_id,))
        template = c.fetchone()
        conn.close()
        
        if not template:
            return
            
        # Open send email window with template
        self.send_email(subject=template[0], body=template[1])
        
    def send_email(self, subject="", body=""):
        email_window = tk.Toplevel(self.root)
        email_window.title("Send Email")
        email_window.geometry("600x500")
        email_window.resizable(False, False)
        email_window.transient(self.root)
        email_window.grab_set()
        
        ttk.Label(email_window, text="To (comma separated):").grid(row=0, column=0, sticky="w", padx=20, pady=10)
        to_entry = ttk.Entry(email_window, width=60)
        to_entry.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(email_window, text="Subject:").grid(row=1, column=0, sticky="w", padx=20, pady=10)
        subject_entry = ttk.Entry(email_window, width=60)
        subject_entry.insert(0, subject)
        subject_entry.grid(row=1, column=1, padx=10, pady=10)
        
        ttk.Label(email_window, text="Body:").grid(row=2, column=0, sticky="nw", padx=20, pady=10)
        body_text = tk.Text(email_window, width=60, height=20)
        body_text.insert("1.0", body)
        body_text.grid(row=2, column=1, padx=10, pady=10)
        
        # Add contacts button
        def add_contacts():
            # Get all contacts
            conn = sqlite3.connect('crm.db')
            c = conn.cursor()
            c.execute("SELECT email FROM contacts WHERE status='Active'")
            contacts = c.fetchall()
            conn.close()
            
            emails = [contact[0] for contact in contacts]
            to_entry.delete(0, tk.END)
            to_entry.insert(0, ", ".join(emails))
            
        ttk.Button(email_window, text="Add All Active Contacts", command=add_contacts).grid(row=3, column=1, sticky="e", padx=10, pady=5)
        
        def send():
            to_emails = to_entry.get().strip().split(",")
            to_emails = [email.strip() for email in to_emails if email.strip()]
            subject = subject_entry.get().strip()
            body = body_text.get("1.0", tk.END).strip()
            
            if not to_emails or not subject or not body:
                messagebox.showerror("Error", "All fields are required")
                return
                
            # In a real application, you would use SMTP settings
            # For this demo, we'll just show a success message
            try:
                # Simulate sending email
                messagebox.showinfo("Success", f"Email sent to {len(to_emails)} recipients")
                email_window.destroy()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to send email: {str(e)}")
                
        ttk.Button(email_window, text="Send Email", command=send).grid(row=4, column=1, sticky="e", padx=10, pady=10)
        
    # Admin functions
    def show_users(self):
        # Clear current view
        for widget in self.root.winfo_children():
            if not isinstance(widget, tk.Menu):
                widget.destroy()
                
        users_frame = ttk.Frame(self.root, padding="20")
        users_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(users_frame, text="User Management", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 15))
        
        # Users table
        columns = ("ID", "Username", "Full Name", "Role", "Email")
        self.users_tree = ttk.Treeview(users_frame, columns=columns, show="headings")
        
        for col in columns:
            self.users_tree.heading(col, text=col)
            if col == "ID":
                self.users_tree.column(col, width=50)
            elif col in ["Username", "Full Name"]:
                self.users_tree.column(col, width=150)
            else:
                self.users_tree.column(col, width=120)
                
        # Load users
        self.load_users()
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(users_frame, orient=tk.VERTICAL, command=self.users_tree.yview)
        self.users_tree.configure(yscroll=scrollbar.set)
        
        self.users_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Buttons
        button_frame = ttk.Frame(users_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(button_frame, text="Add User", command=self.add_user).pack(side=tk.LEFT)
        ttk.Button(button_frame, text="Edit User", command=self.edit_user).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(button_frame, text="Delete User", command=self.delete_user).pack(side=tk.LEFT, padx=(10, 0))
        
    def load_users(self):
        # Clear existing items
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)
            
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT id, username, full_name, role, email FROM users ORDER BY username")
        users = c.fetchall()
        conn.close()
        
        for user in users:
            self.users_tree.insert("", "end", values=user)
            
    def add_user(self):
        user_window = tk.Toplevel(self.root)
        user_window.title("Add New User")
        user_window.geometry("400x350")
        user_window.resizable(False, False)
        user_window.transient(self.root)
        user_window.grab_set()
        
        fields = [
            ("Username:", "username"),
            ("Password:", "password"),
            ("Full Name:", "full_name"),
            ("Email:", "email")
        ]
        
        entries = {}
        for i, (label, field) in enumerate(fields):
            ttk.Label(user_window, text=label).grid(row=i, column=0, sticky="w", padx=20, pady=10)
            if field == "password":
                entry = ttk.Entry(user_window, width=30, show="*")
            else:
                entry = ttk.Entry(user_window, width=30)
            entry.grid(row=i, column=1, padx=10, pady=10)
            entries[field] = entry
            
        ttk.Label(user_window, text="Role:").grid(row=4, column=0, sticky="w", padx=20, pady=10)
        role_var = tk.StringVar()
        role_combo = ttk.Combobox(user_window, textvariable=role_var, 
                                 values=["Admin", "Manager", "Agent"], width=27)
        role_combo.set("Agent")
        role_combo.grid(row=4, column=1, padx=10, pady=10)
        
        def save_user():
            try:
                username = entries["username"].get().strip()
                password = entries["password"].get().strip()
                full_name = entries["full_name"].get().strip()
                email = entries["email"].get().strip()
                role = role_var.get()
                
                if not username or not password or not full_name:
                    messagebox.showerror("Error", "Username, Password, and Full Name are required")
                    return
                    
                hashed_pw = hash_password(password)
                
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("""INSERT INTO users (username, password, role, email, full_name) 
                            VALUES (?, ?, ?, ?, ?)""",
                         (username, hashed_pw, role, email, full_name))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "User added successfully")
                user_window.destroy()
                self.load_users()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "A user with this username already exists")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add user: {str(e)}")
                
        ttk.Button(user_window, text="Save User", command=save_user).grid(row=5, column=0, columnspan=2, pady=20)
        
    def edit_user(self):
        # Get selected user
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a user to edit")
            return
            
        item = self.users_tree.item(selection[0])
        user_id = item['values'][0]
        
        # Don't allow editing the admin user
        if user_id == 1:
            messagebox.showwarning("Warning", "Cannot edit the admin user")
            return
            
        # Fetch user details
        conn = sqlite3.connect('crm.db')
        c = conn.cursor()
        c.execute("SELECT username, full_name, role, email FROM users WHERE id=?", (user_id,))
        user = c.fetchone()
        conn.close()
        
        if not user:
            return
            
        # Create edit window
        edit_window = tk.Toplevel(self.root)
        edit_window.title("Edit User")
        edit_window.geometry("400x350")
        edit_window.resizable(False, False)
        edit_window.transient(self.root)
        edit_window.grab_set()
        
        fields = [
            ("Username:", "username", user[0]),
            ("Full Name:", "full_name", user[1]),
            ("Email:", "email", user[3])
        ]
        
        entries = {}
        for i, (label, field, value) in enumerate(fields):
            ttk.Label(edit_window, text=label).grid(row=i, column=0, sticky="w", padx=20, pady=10)
            entry = ttk.Entry(edit_window, width=30)
            entry.insert(0, value)
            entry.grid(row=i, column=1, padx=10, pady=10)
            entries[field] = entry
            
        ttk.Label(edit_window, text="Role:").grid(row=3, column=0, sticky="w", padx=20, pady=10)
        role_var = tk.StringVar()
        role_combo = ttk.Combobox(edit_window, textvariable=role_var, 
                                 values=["Admin", "Manager", "Agent"], width=27)
        role_combo.set(user[2])
        role_combo.grid(row=3, column=1, padx=10, pady=10)
        
        # Password change option
        ttk.Label(edit_window, text="New Password (optional):").grid(row=4, column=0, sticky="w", padx=20, pady=10)
        password_entry = ttk.Entry(edit_window, width=30, show="*")
        password_entry.grid(row=4, column=1, padx=10, pady=10)
        
        def update_user():
            try:
                username = entries["username"].get().strip()
                full_name = entries["full_name"].get().strip()
                email = entries["email"].get().strip()
                role = role_var.get()
                new_password = password_entry.get().strip()
                
                if not username or not full_name:
                    messagebox.showerror("Error", "Username and Full Name are required")
                    return
                    
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                
                if new_password:
                    hashed_pw = hash_password(new_password)
                    c.execute("""UPDATE users SET username=?, password=?, role=?, email=?, full_name=? 
                                WHERE id=?""",
                             (username, hashed_pw, role, email, full_name, user_id))
                else:
                    c.execute("""UPDATE users SET username=?, role=?, email=?, full_name=? 
                                WHERE id=?""",
                             (username, role, email, full_name, user_id))
                             
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "User updated successfully")
                edit_window.destroy()
                self.load_users()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "A user with this username already exists")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update user: {str(e)}")
                
        ttk.Button(edit_window, text="Update User", command=update_user).grid(row=5, column=0, columnspan=2, pady=20)
        
    def delete_user(self):
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a user to delete")
            return
            
        item = self.users_tree.item(selection[0])
        user_id = item['values'][0]
        
        # Don't allow deleting the admin user
        if user_id == 1:
            messagebox.showwarning("Warning", "Cannot delete the admin user")
            return
            
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this user?"):
            try:
                conn = sqlite3.connect('crm.db')
                c = conn.cursor()
                c.execute("DELETE FROM users WHERE id=?", (user_id,))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", "User deleted successfully")
                self.load_users()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete user: {str(e)}")
                
    def show_settings(self):
        messagebox.showinfo("Settings", "System settings would be configured here in a real application.")
        
# Main application
if __name__ == "__main__":
    init_db()
    root = tk.Tk()
    app = CRMApp(root)
    root.mainloop()