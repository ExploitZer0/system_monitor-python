# system_monitor_gui.py
import psutil
import time
import threading
import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.animation import FuncAnimation
from collections import deque
import numpy as np

class RealTimeSystemMonitor:
    def __init__(self, root):
        self.root = root
        self.root.title("System Monitor - Tempo Reale")
        self.root.geometry("1000x700")
        self.root.configure(bg='#2c3e50')
        
        # Dati per i grafici
        self.max_history = 100
        self.time_data = deque(maxlen=self.max_history)
        self.cpu_data = deque(maxlen=self.max_history)
        self.memory_data = deque(maxlen=self.max_history)
        self.disk_data = deque(maxlen=self.max_history)
        self.net_sent_data = deque(maxlen=self.max_history)
        self.net_recv_data = deque(maxlen=self.max_history)
        
        # Inizializza i dati
        for i in range(self.max_history):
            self.time_data.append(i)
            self.cpu_data.append(0)
            self.memory_data.append(0)
            self.disk_data.append(0)
            self.net_sent_data.append(0)
            self.net_recv_data.append(0)
        
        self.setup_gui()
        self.running = True
        self.start_monitoring()
    
    def setup_gui(self):
        # Frame principale
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configura grid per espansione
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Header con statistiche
        header_frame = ttk.Frame(main_frame)
        header_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.cpu_label = ttk.Label(header_frame, text="CPU: 0%", font=('Arial', 12, 'bold'), foreground='#3498db')
        self.cpu_label.pack(side=tk.LEFT, padx=10)
        
        self.memory_label = ttk.Label(header_frame, text="Memoria: 0%", font=('Arial', 12, 'bold'), foreground='#e74c3c')
        self.memory_label.pack(side=tk.LEFT, padx=10)
        
        self.disk_label = ttk.Label(header_frame, text="Disco: 0%", font=('Arial', 12, 'bold'), foreground='#2ecc71')
        self.disk_label.pack(side=tk.LEFT, padx=10)
        
        # Frame per i grafici
        graph_frame = ttk.Frame(main_frame)
        graph_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        graph_frame.columnconfigure(0, weight=1)
        graph_frame.rowconfigure(0, weight=1)
        
        # Crea figura e subplots
        self.fig, ((self.ax1, self.ax2), (self.ax3, self.ax4)) = plt.subplots(2, 2, figsize=(10, 8))
        self.fig.set_facecolor('#ecf0f1')
        
        # Configura grafici
        self.setup_plots()
        
        # Canvas per i grafici
        self.canvas = FigureCanvasTkAgg(self.fig, master=graph_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # Pulsanti
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, pady=10)
        
        ttk.Button(button_frame, text="Aggiorna", command=self.update_data).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Salva Report", command=self.save_report).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Esci", command=self.exit_app).pack(side=tk.LEFT, padx=5)
    
    def setup_plots(self):
        # Grafico CPU
        self.cpu_line, = self.ax1.plot(self.time_data, self.cpu_data, 'b-', linewidth=2)
        self.ax1.set_title('Utilizzo CPU', fontsize=12, fontweight='bold', color='#3498db')
        self.ax1.set_ylabel('Percentuale (%)')
        self.ax1.set_ylim(0, 100)
        self.ax1.grid(True, alpha=0.3)
        self.ax1.set_facecolor('#f8f9fa')
        
        # Grafico Memoria
        self.memory_line, = self.ax2.plot(self.time_data, self.memory_data, 'r-', linewidth=2)
        self.ax2.set_title('Utilizzo Memoria', fontsize=12, fontweight='bold', color='#e74c3c')
        self.ax2.set_ylabel('Percentuale (%)')
        self.ax2.set_ylim(0, 100)
        self.ax2.grid(True, alpha=0.3)
        self.ax2.set_facecolor('#f8f9fa')
        
        # Grafico Disco
        self.disk_line, = self.ax3.plot(self.time_data, self.disk_data, 'g-', linewidth=2)
        self.ax3.set_title('Utilizzo Disco', fontsize=12, fontweight='bold', color='#2ecc71')
        self.ax3.set_ylabel('Percentuale (%)')
        self.ax3.set_xlabel('Tempo (secondi)')
        self.ax3.set_ylim(0, 100)
        self.ax3.grid(True, alpha=0.3)
        self.ax3.set_facecolor('#f8f9fa')
        
        # Grafico Network
        self.net_sent_line, = self.ax4.plot(self.time_data, self.net_sent_data, 'orange', linewidth=2, label='Invio')
        self.net_recv_line, = self.ax4.plot(self.time_data, self.net_recv_data, 'purple', linewidth=2, label='Ricezione')
        self.ax4.set_title('Attività di Rete', fontsize=12, fontweight='bold', color='#9b59b6')
        self.ax4.set_ylabel('Bytes/s')
        self.ax4.set_xlabel('Tempo (secondi)')
        self.ax4.legend()
        self.ax4.grid(True, alpha=0.3)
        self.ax4.set_facecolor('#f8f9fa')
        
        self.fig.tight_layout()
    
    def get_system_stats(self):
        # Ottieni statistiche di rete
        net_before = psutil.net_io_counters()
        time.sleep(0.1)
        net_after = psutil.net_io_counters()
        
        net_sent = (net_after.bytes_sent - net_before.bytes_sent) * 10
        net_recv = (net_after.bytes_recv - net_before.bytes_recv) * 10
        
        return {
            'cpu': psutil.cpu_percent(interval=0.1),
            'memory': psutil.virtual_memory().percent,
            'disk': psutil.disk_usage('/').percent,
            'net_sent': net_sent,
            'net_recv': net_recv
        }
    
    def update_data(self):
        stats = self.get_system_stats()
        
        # Aggiorna i dati
        self.cpu_data.append(stats['cpu'])
        self.memory_data.append(stats['memory'])
        self.disk_data.append(stats['disk'])
        self.net_sent_data.append(stats['net_sent'])
        self.net_recv_data.append(stats['net_recv'])
        
        # Aggiorna le label
        self.cpu_label.config(text=f"CPU: {stats['cpu']:.1f}%")
        self.memory_label.config(text=f"Memoria: {stats['memory']:.1f}%")
        self.disk_label.config(text=f"Disco: {stats['disk']:.1f}%")
        
        # Aggiorna i grafici
        self.cpu_line.set_ydata(self.cpu_data)
        self.memory_line.set_ydata(self.memory_data)
        self.disk_line.set_ydata(self.disk_data)
        self.net_sent_line.set_ydata(self.net_sent_data)
        self.net_recv_line.set_ydata(self.net_recv_data)
        
        # Aggiorna gli assi Y per il network
        max_net = max(max(self.net_sent_data), max(self.net_recv_data)) * 1.1
        self.ax4.set_ylim(0, max_net if max_net > 0 else 100)
        
        # Ridisegna il canvas
        self.canvas.draw()
        
        # Programma il prossimo aggiornamento
        if self.running:
            self.root.after(1000, self.update_data)
    
    def start_monitoring(self):
        self.running = True
        self.update_data()
    
    def stop_monitoring(self):
        self.running = False
    
    def save_report(self):
        # Salva un'immagine del report
        filename = f"system_report_{time.strftime('%Y%m%d_%H%M%S')}.png"
        self.fig.savefig(filename, dpi=100, bbox_inches='tight')
        print(f"Report salvato come {filename}")
    
    def exit_app(self):
        self.stop_monitoring()
        self.root.quit()
        self.root.destroy()

def get_top_processes():
    """Restituisce i processi più pesanti per memoria"""
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'memory_percent', 'cpu_percent']):
        try:
            if proc.info['memory_percent'] is not None:
                processes.append((
                    proc.info['memory_percent'] or 0,
                    proc.info['cpu_percent'] or 0,
                    proc.info['name'] or 'Unknown'
                ))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    processes.sort(reverse=True, key=lambda x: x[0])
    return processes[:5]

class ProcessMonitor:
    """Monitor separato per i processi"""
    def __init__(self, root):
        self.root = root
        self.setup_process_gui()
        self.update_process_list()
    
    def setup_process_gui(self):
        process_frame = ttk.LabelFrame(self.root, text="Top Processi - Utilizzo Memoria", padding="10")
        process_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), padx=10, pady=10)
        
        self.tree = ttk.Treeview(process_frame, columns=('Name', 'Memory', 'CPU'), show='headings', height=6)
        self.tree.heading('Name', text='Nome Processo')
        self.tree.heading('Memory', text='Memoria (%)')
        self.tree.heading('CPU', text='CPU (%)')
        
        self.tree.column('Name', width=250)
        self.tree.column('Memory', width=100)
        self.tree.column('CPU', width=100)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        ttk.Button(process_frame, text="Aggiorna Processi", command=self.update_process_list).pack(pady=5)
    
    def update_process_list(self):
        # Pulisci la lista
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Aggiungi i processi
        for mem, cpu, name in get_top_processes():
            self.tree.insert('', 'end', values=(name[:30], f"{mem:.1f}", f"{cpu:.1f}"))
        
        # Programma il prossimo aggiornamento
        self.root.after(5000, self.update_process_list)

if __name__ == "__main__":
    root = tk.Tk()
    app = RealTimeSystemMonitor(root)
    process_monitor = ProcessMonitor(root)
    
    # Stile moderno
    style = ttk.Style()
    style.theme_use('clam')
    
    # Configura colori
    style.configure('TFrame', background='#2c3e50')
    style.configure('TLabel', background='#2c3e50', foreground='white')
    style.configure('TButton', background='#34495e', foreground='white')
    style.configure('TLabelframe', background='#2c3e50', foreground='white')
    style.configure('TLabelframe.Label', background='#2c3e50', foreground='white')
    style.configure('Treeview', background='#ecf0f1', fieldbackground='#ecf0f1', foreground='#2c3e50')
    style.configure('Treeview.Heading', background='#34495e', foreground='white')
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        app.stop_monitoring()
