"""DNS Record Lookup Tool with GUI"""

import tkinter as tk
from tkinter import ttk, messagebox
import dns.resolver
import threading


class DNSLookupApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DNS Record Lookup")
        self.root.geometry("600x450")
        self.root.minsize(500, 400)
        
        self.setup_ui()
    
    def setup_ui(self):
        # Main frame with padding
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky="nsew")
        
        # Configure grid weights for resizing
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Website input
        ttk.Label(main_frame, text="Website:").grid(row=0, column=0, sticky="w", pady=5)
        self.website_entry = ttk.Entry(main_frame, width=40)
        self.website_entry.grid(row=0, column=1, sticky="ew", padx=(5, 0), pady=5)
        self.website_entry.bind("<Return>", lambda e: self.lookup_dns())
        
        # Lookup button
        self.lookup_btn = ttk.Button(main_frame, text="Lookup DNS", command=self.lookup_dns)
        self.lookup_btn.grid(row=0, column=2, padx=(10, 0), pady=5)
        
        # Record type selection
        ttk.Label(main_frame, text="Record Types:").grid(row=1, column=0, sticky="w", pady=5)
        
        types_frame = ttk.Frame(main_frame)
        types_frame.grid(row=1, column=1, columnspan=2, sticky="w", padx=(5, 0))
        
        self.record_types = {
            'A': tk.BooleanVar(value=True),
            'AAAA': tk.BooleanVar(value=True),
            'MX': tk.BooleanVar(value=True),
            'NS': tk.BooleanVar(value=True),
            'TXT': tk.BooleanVar(value=False),
            'CNAME': tk.BooleanVar(value=False),
        }
        
        for i, (rtype, var) in enumerate(self.record_types.items()):
            ttk.Checkbutton(types_frame, text=rtype, variable=var).grid(row=0, column=i, padx=5)
        
        # Results display
        ttk.Label(main_frame, text="Results:").grid(row=2, column=0, sticky="nw", pady=5)
        
        # Treeview for results
        result_frame = ttk.Frame(main_frame)
        result_frame.grid(row=2, column=1, columnspan=2, sticky="nsew", padx=(5, 0), pady=5)
        result_frame.columnconfigure(0, weight=1)
        result_frame.rowconfigure(0, weight=1)
        
        self.tree = ttk.Treeview(result_frame, columns=("type", "value"), show="headings")
        self.tree.heading("type", text="Record Type")
        self.tree.heading("value", text="Value")
        self.tree.column("type", width=100, minwidth=80)
        self.tree.column("value", width=400, minwidth=200)
        
        scrollbar_y = ttk.Scrollbar(result_frame, orient="vertical", command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(result_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        
        # Status bar
        self.status_var = tk.StringVar(value="Enter a website and click 'Lookup DNS'")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0))
    
    def lookup_dns(self):
        website = self.website_entry.get().strip()
        if not website:
            messagebox.showwarning("Input Required", "Please enter a website name.")
            return
        
        # Remove protocol if present
        website = website.replace("https://", "").replace("http://", "")
        website = website.rstrip("/")
        
        # Get selected record types
        selected_types = [rtype for rtype, var in self.record_types.items() if var.get()]
        if not selected_types:
            messagebox.showwarning("Selection Required", "Please select at least one record type.")
            return
        
        # Clear previous results
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Disable button during lookup
        self.lookup_btn.config(state="disabled")
        self.status_var.set(f"Looking up DNS records for {website}...")
        
        # Run lookup in background thread
        thread = threading.Thread(target=self.perform_lookup, args=(website, selected_types))
        thread.daemon = True
        thread.start()
    
    def perform_lookup(self, website, record_types):
        results = []
        errors = []
        
        for rtype in record_types:
            try:
                answers = dns.resolver.resolve(website, rtype)
                for rdata in answers:
                    results.append((rtype, rdata.to_text()))
            except dns.resolver.NoAnswer:
                pass  # No records of this type
            except dns.resolver.NXDOMAIN:
                errors.append(f"Domain '{website}' does not exist")
                break
            except dns.resolver.NoNameservers:
                errors.append("No nameservers available")
                break
            except dns.resolver.Timeout:
                errors.append(f"Timeout looking up {rtype} record")
            except Exception as e:
                errors.append(f"Error looking up {rtype}: {str(e)}")
        
        # Update UI from main thread
        self.root.after(0, lambda: self.display_results(website, results, errors))
    
    def display_results(self, website, results, errors):
        self.lookup_btn.config(state="normal")
        
        if errors:
            for error in errors:
                self.tree.insert("", "end", values=("Error", error))
            self.status_var.set(f"Completed with errors for {website}")
        elif results:
            for rtype, value in results:
                self.tree.insert("", "end", values=(rtype, value))
            self.status_var.set(f"Found {len(results)} record(s) for {website}")
        else:
            self.tree.insert("", "end", values=("Info", "No DNS records found"))
            self.status_var.set(f"No records found for {website}")


def main():
    root = tk.Tk()
    app = DNSLookupApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
