"""Desktop interface for the single-CPU Windows XP on 386 media profile."""
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .setup386_ui_text import SPANISH, diagnostic

ROOT = Path(__file__).resolve().parents[1]


def worker_command(*arguments):
    interpreter = Path(sys.executable)
    if interpreter.name.lower() == 'pythonw.exe':
        interpreter = interpreter.with_name('python.exe')
    return [str(interpreter), '-B', '-u', '-X', 'utf8', str(ROOT / 'tools/build_setup_iso.py'), *arguments]


class Application:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.generation = 0
        self.busy = False
        self.matched = False
        self.delay = None
        self.language = tk.StringVar(root, 'English')
        self.captions = {}
        self.status_key = 'Ready'
        self.edition_key = 'Select an original XP SP3 x86 disc image.'
        self.edition_detail = ''
        self.log_lines = []
        frame = ttk.Frame(root, padding=18)
        frame.pack(fill='both', expand=True)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(6, weight=1)
        ttk.Label(frame, textvariable=self.caption('Build a Windows XP ISO for 386'), font=('Segoe UI', 18)).grid(
            row=0, column=0, columnspan=2, sticky='w', pady=(0, 10))
        languages = ttk.Frame(frame)
        languages.grid(row=0, column=2, sticky='e', padx=(8, 0))
        ttk.Label(languages, textvariable=self.caption('Language')).pack(side='left', padx=(0, 4))
        ttk.Combobox(languages, textvariable=self.language, values=('English', 'Español'),
                     state='readonly', width=9).pack(side='left')
        self.fields = {}
        self.inputs = []
        for row, (name, caption) in enumerate([('iso', 'Original ISO'), ('kernel', 'Reference kernel (NTOSKRNL.EXE)'),
                                               ('output', 'New output ISO')], 1):
            ttk.Label(frame, textvariable=self.caption(caption)).grid(row=row, column=0, sticky='w')
            value = self.fields[name] = tk.StringVar()
            entry = ttk.Entry(frame, textvariable=value, width=54)
            entry.grid(row=row, column=1, sticky='ew', padx=8, pady=4)
            button = ttk.Button(frame, textvariable=self.caption('Browse…'), command=lambda key=name: self.browse(key))
            button.grid(row=row, column=2)
            self.inputs.extend([entry, button])
        self.edition = tk.StringVar(root)
        ttk.Label(frame, textvariable=self.edition, wraplength=640).grid(row=4, column=0, columnspan=3, sticky='w')
        buttons = ttk.Frame(frame)
        buttons.grid(row=5, column=0, columnspan=3, sticky='ew', pady=10)
        self.verify = ttk.Button(buttons, textvariable=self.caption('Verify existing ISO…'), command=self.check)
        self.verify.pack(side='left')
        self.create = ttk.Button(buttons, textvariable=self.caption('Build ISO'), command=self.build, state='disabled')
        self.create.pack(side='right')
        self.log = tk.Text(frame, height=9, wrap='word', state='disabled')
        self.log.grid(row=6, column=0, columnspan=3, sticky='nsew')
        self.status = tk.StringVar(root)
        ttk.Label(frame, textvariable=self.status).grid(row=7, column=0, columnspan=3, sticky='w', pady=(8, 0))
        self.fields['iso'].trace_add('write', self.schedule)
        for key in ('kernel', 'output'):
            self.fields[key].trace_add('write', self.refresh)
        self.timer = root.after(100, self.pump)
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.language.trace_add('write', self.change_language)
        self.change_language()

    def translate(self, key):
        return SPANISH[key] if self.language.get() == 'Español' else key

    def caption(self, key):
        if key not in self.captions:
            self.captions[key] = tk.StringVar(self.root)
        return self.captions[key]

    def show_edition(self):
        if self.edition_key == 'error':
            self.edition.set(diagnostic(self.edition_detail, self.language.get()))
        else:
            self.edition.set(' · '.join(filter(None, (self.edition_detail, self.translate(self.edition_key)))))

    def set_status(self, key):
        self.status_key = key
        self.status.set(self.translate(key))

    def change_language(self, *_):
        self.root.title(self.translate('Windows XP on 386 · ISO Builder'))
        for key, variable in self.captions.items():
            variable.set(self.translate(key))
        self.set_status(self.status_key)
        self.show_edition()
        self.log.configure(state='normal')
        self.log.delete('1.0', 'end')
        self.log.insert('end', ''.join(diagnostic(line, self.language.get()) for line in self.log_lines))
        self.log.see('end')
        self.log.configure(state='disabled')

    def browse(self, key):
        types = [(self.translate('Windows kernel'), '*.exe')] if key == 'kernel' else [(self.translate('ISO image'), '*.iso')]
        if key == 'output':
            path = filedialog.asksaveasfilename(title=self.translate('Save the new ISO'), defaultextension='.iso', filetypes=types)
        else:
            title = 'Select the reference kernel' if key == 'kernel' else 'Select the original ISO'
            path = filedialog.askopenfilename(title=self.translate(title), filetypes=types)
        if path:
            self.fields[key].set(path)

    def refresh(self, *_):
        ready = self.matched and all(v.get().strip() for v in self.fields.values())
        self.create.configure(state='normal' if ready and not self.busy else 'disabled')

    def schedule(self, *_):
        self.generation += 1
        self.matched = False
        self.refresh()
        if self.delay:
            self.root.after_cancel(self.delay)
        path = self.fields['iso'].get().strip()
        self.edition_detail = ''
        self.edition_key = 'Identifying the edition…' if path else 'Select an original XP SP3 x86 disc image.'
        self.show_edition()
        if path:
            self.delay = self.root.after(300, lambda: threading.Thread(
                target=self.identify, args=(self.generation, path), daemon=True).start())

    def identify(self, generation, path):
        try:
            from .setup386_inputs import inspect_media
            info, _ = inspect_media(path)
            match = True
            label = ' · '.join(filter(None, [info['display_name'], info['language']]))
        except Exception as error:
            match, label = False, str(error)
        self.events.put(('edition', generation, match, label))

    def build(self):
        if self.busy or not self.matched:
            return
        args = []
        for name, value in self.fields.items():
            args.extend(['--' + name, value.get().strip()])
        self.launch(args)

    def check(self):
        path = filedialog.askopenfilename(title=self.translate('Select an ISO to verify'),
                                          filetypes=[(self.translate('ISO image'), '*.iso')])
        if path:
            self.launch(['--verify', path])

    def launch(self, args):
        if self.busy:
            return
        self.busy = True
        for control in [*self.inputs, self.create, self.verify]:
            control.configure(state='disabled')
        self.set_status('Verifying…' if '--verify' in args else 'Building…')
        threading.Thread(target=self.worker, args=(args,), daemon=True).start()

    def worker(self, args):
        result = 2
        try:
            with subprocess.Popen(worker_command(*args), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, encoding='utf-8', errors='replace',
                                  creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) as process:
                for line in process.stdout:
                    self.events.put(('line', line))
                result = process.wait()
        except OSError as error:
            self.events.put(('line', str(error) + '\n'))
        self.events.put(('done', result))

    def pump(self):
        while True:
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            if event[0] == 'edition':
                if event[1] == self.generation:
                    self.matched = event[2]
                    self.edition_key = 'Compatible components' if self.matched else 'error'
                    self.edition_detail = event[3]
                    self.show_edition()
                    self.refresh()
            elif event[0] == 'line':
                self.log.configure(state='normal')
                self.log_lines.append(event[1])
                self.log.insert('end', diagnostic(event[1], self.language.get()))
                self.log.see('end')
                self.log.configure(state='disabled')
            else:
                self.busy = False
                self.set_status('ISO verified.' if event[1] == 0 else 'See the log for details.')
                for control in [*self.inputs, self.verify]:
                    control.configure(state='normal')
                self.refresh()
        self.timer = self.root.after(100, self.pump)

    def close(self):
        if self.busy:
            messagebox.showinfo(self.translate('Operation in progress'), self.translate('Please wait for the operation to finish.'))
        else:
            self.root.destroy()


def start():
    root = tk.Tk()
    Application(root)
    root.mainloop()
