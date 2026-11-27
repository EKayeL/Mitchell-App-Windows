"""Mitchell Lab Analysis — local Tkinter release (COSINOR intentionally unavailable).

Uses the same analysis_core adapters and original QBA/Venn/Manhattan R sources
as the QBA-enabled web app. No web host or browser required.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from queue import Empty, Queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import analysis_core as core

APP_NAME = 'Mitchell Lab Analysis'
HOME = Path.home()
LOG = (Path(os.environ['LOCALAPPDATA']) / 'MitchellLabAnalysis' / 'Logs' / 'MitchellLabAnalysis.log') if os.name == 'nt' and os.environ.get('LOCALAPPDATA') else (HOME / 'Library' / 'Logs' / 'MitchellLabAnalysis.log')
LOG.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(filename=LOG, level=logging.INFO,
                    format='%(asctime)s %(levelname)s %(message)s')


class FilePanel(ttk.Frame):
    def __init__(self, root, parent, *, title, explanation, extensions, max_count):
        super().__init__(parent, padding=(20, 16))
        self.root = root
        self.extensions = extensions
        self.max_count = max_count
        self.paths: list[Path] = []
        ttk.Label(self, text=title, font=('Helvetica', 17, 'bold')).pack(anchor='w')
        ttk.Label(self, text=explanation, wraplength=800,
                  justify='left').pack(anchor='w', pady=(5, 14))
        ttk.Label(self, text='Selected input files',
                  font=('Helvetica', 11, 'bold')).pack(anchor='w')
        fileframe = ttk.Frame(self)
        fileframe.pack(fill='x', pady=(4, 7))
        self.listbox = tk.Listbox(fileframe, height=5, selectmode=tk.EXTENDED)
        self.listbox.pack(side='left', fill='both', expand=True)
        scroll = ttk.Scrollbar(fileframe, orient='vertical', command=self.listbox.yview)
        scroll.pack(side='right', fill='y')
        self.listbox.configure(yscrollcommand=scroll.set)
        actions = ttk.Frame(self)
        actions.pack(fill='x', pady=(0, 16))
        ttk.Button(actions, text='Add input file(s)', command=self.choose_files).pack(side='left')
        ttk.Button(actions, text='Remove selected', command=self.remove_selected).pack(side='left', padx=8)
        ttk.Button(actions, text='Clear', command=self.clear_files).pack(side='left')
        self.form = ttk.Frame(self)
        self.form.pack(fill='x')
        self.status = tk.StringVar(value='Ready.')
        ttk.Separator(self).pack(fill='x', pady=(20, 10))
        ttk.Label(self, textvariable=self.status, wraplength=800).pack(anchor='w')

    def choose_files(self):
        filetypes = [('Supported files', ' '.join('*' + ext for ext in self.extensions)),
                     ('All files', '*.*')]
        values = filedialog.askopenfilenames(parent=self.root, title='Select analysis files', filetypes=filetypes)
        if not values:
            return
        current = {str(p) for p in self.paths}
        for value in values:
            path = Path(value)
            if not path.is_file():
                continue
            if path.suffix.lower() not in self.extensions:
                continue
            if str(path) not in current:
                self.paths.append(path)
                current.add(str(path))
        if len(self.paths) > self.max_count:
            self.paths = self.paths[:self.max_count]
            messagebox.showwarning('Too many files', f'This program accepts up to {self.max_count} files.', parent=self.root)
        self.update_list()

    def remove_selected(self):
        chosen = set(self.listbox.curselection())
        self.paths = [path for i, path in enumerate(self.paths) if i not in chosen]
        self.update_list()

    def clear_files(self):
        self.paths.clear()
        self.update_list()

    def update_list(self):
        self.listbox.delete(0, tk.END)
        for path in self.paths:
            self.listbox.insert(tk.END, str(path))
        self.status.set(f'{len(self.paths)} file(s) selected.' if self.paths else 'Ready.')

    def inputs(self):
        if not self.paths:
            raise core.AnalysisError('Select at least one input file.')
        return [(p.name, p.read_bytes()) for p in self.paths]

    def entry(self, label, default='', *, width=26):
        row = ttk.Frame(self.form)
        row.pack(fill='x', pady=(0, 8))
        ttk.Label(row, text=label, width=26).pack(side='left')
        var = tk.StringVar(value=default)
        ttk.Entry(row, textvariable=var, width=width).pack(side='left', fill='x', expand=True)
        return var

    def run_button(self, caption, command):
        button = ttk.Button(self.form, text=caption, command=command)
        button.pack(anchor='w', pady=(12, 0))
        return button


class MitchellApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry('990x720')
        self.minsize(760, 570)
        self.queue: Queue = Queue()
        self.busy = False
        style = ttk.Style(self)
        if 'clam' in style.theme_names():
            style.theme_use('clam')
        style.configure('TNotebook.Tab', padding=(13, 9))
        wrap = ttk.Frame(self, padding=(12, 12))
        wrap.pack(fill='both', expand=True)
        ttk.Label(wrap, text='MITCHELL LAB', font=('Helvetica', 12, 'bold')).pack(anchor='w')
        ttk.Label(wrap, text='Analysis Tools — Local Desktop Release',
                  font=('Helvetica', 20, 'bold')).pack(anchor='w', pady=(2, 9))
        ttk.Label(wrap, text='Files are analyzed on this computer. Save result ZIPs to keep outputs. COSINOR is under development.',
                  wraplength=850).pack(anchor='w', pady=(0, 10))
        self.tabs = ttk.Notebook(wrap)
        self.tabs.pack(fill='both', expand=True)
        self.make_convert()
        self.make_qba()
        self.make_venn()
        self.make_manhattan()
        self.make_cosinor_placeholder()
        self.after(100, self.consume_queue)
        self.protocol('WM_DELETE_WINDOW', self.destroy)

    def add_tab(self, tab_name, **kwargs):
        parent = ttk.Frame(self.tabs)
        self.tabs.add(parent, text=tab_name)
        panel = FilePanel(self, parent, **kwargs)
        panel.pack(fill='both', expand=True)
        return panel

    def dispatch(self, panel, action, *, after_success=None):
        if self.busy:
            messagebox.showinfo('Analysis running', 'Finish the current analysis before starting another.', parent=self)
            return
        self.busy = True
        panel.status.set('Running analysis. The window will remain responsive.')

        def job():
            try:
                result = action()
                self.queue.put(('success', panel, result, after_success))
            except Exception as exc:
                logging.exception('Analysis failed')
                self.queue.put(('failure', panel, str(exc), None))

        threading.Thread(target=job, daemon=True).start()

    def consume_queue(self):
        try:
            while True:
                kind, panel, result, callback = self.queue.get_nowait()
                self.busy = False
                if kind == 'failure':
                    panel.status.set('Analysis failed. See error dialog.')
                    messagebox.showerror('Analysis failed',
                                         str(result)[-4000:] + '\n\nLog: ' + str(LOG), parent=self)
                else:
                    panel.status.set('Analysis complete.')
                    if callback:
                        try:
                            callback(result)
                        except Exception:
                            logging.exception('Result handling failed')
                            messagebox.showerror('Result error', 'Could not display results; see the application log.', parent=self)
        except Empty:
            pass
        self.after(100, self.consume_queue)

    def save_zip(self, data: bytes, filename):
        path = filedialog.asksaveasfilename(
            parent=self, title='Save analysis results', defaultextension='.zip',
            initialfile=filename, filetypes=[('ZIP archive', '*.zip')])
        if not path:
            messagebox.showinfo('Results not saved', 'Analysis completed, but the results were not saved.', parent=self)
            return
        Path(path).write_bytes(data)
        messagebox.showinfo('Saved', 'Results saved to:\n' + str(path), parent=self)

    def make_convert(self):
        p = self.add_tab('Convert Txt', title='Convert TXT / IOX',
                         explanation='Convert IOX text exports to Excel; clean them when the file matches the expected EMKA format.',
                         extensions={'.txt', '.iox'}, max_count=10)
        p.run_button('Convert selected files', lambda:
            self.dispatch(p, lambda: core.convert_io(p.inputs()),
                          after_success=lambda result: self.save_zip(result[0], 'Mitchell_Converted_IOX.zip')))

    def make_qba(self):
        p = self.add_tab('Quiet Breathing', title='Quiet Breathing Analysis',
                         explanation='Runs the supplied QBA R Markdown on cleaned Excel files. Classify every Protocol Type label before analysis.',
                         extensions={'.xlsx'}, max_count=5)
        prefix = p.entry('Rat light type / output tag', 'LD')

        def start():
            try:
                files = p.inputs()
                labels = core.qba_protocol_labels(files)
                tag = core.validate_stub(prefix.get().strip())
            except Exception as exc:
                messagebox.showerror('QBA input error', str(exc), parent=self)
                return
            if len(labels) > 80:
                messagebox.showerror('Too many protocols', 'Please reduce inputs to 80 distinct Protocol Type labels.', parent=self)
                return
            popup = tk.Toplevel(self)
            popup.title('QBA — classify protocols')
            popup.geometry('660x540')
            popup.transient(self)
            popup.grab_set()
            ttk.Label(popup, text='Assign every Protocol Type to one category',
                      font=('Helvetica', 14, 'bold')).pack(anchor='w', padx=14, pady=(12, 7))
            ttk.Label(popup, text='Baseline and excluded labels are interpreted using the original QBA rules.',
                      wraplength=620).pack(anchor='w', padx=14, pady=(0, 7))
            canvas = tk.Canvas(popup, highlightthickness=0)
            scroll = ttk.Scrollbar(popup, orient='vertical', command=canvas.yview)
            container = ttk.Frame(canvas, padding=(12, 4))
            container.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
            canvas.create_window((0, 0), window=container, anchor='nw')
            canvas.configure(yscrollcommand=scroll.set)
            canvas.pack(side='left', fill='both', expand=True)
            scroll.pack(side='right', fill='y')
            chosen = {}
            for label in labels:
                if label in ('Quiet Breathing','Normoxia Baseline'):
                    default = 'Baseline'
                elif label == 'Acclimation':
                    default = 'Excluded'
                else:
                    default = 'Challenge'
                row = ttk.Frame(container)
                row.pack(fill='x', pady=4)
                ttk.Label(row, text=label, width=35).pack(side='left')
                value = tk.StringVar(value=default)
                ttk.Combobox(row, textvariable=value,
                             values=('Baseline', 'Challenge', 'Excluded'),
                             state='readonly', width=17).pack(side='left')
                chosen[label] = value
            footer = ttk.Frame(container)
            footer.pack(fill='x', pady=16)

            def submit():
                groups = {c: [label for label, value in chosen.items() if value.get() == c]
                          for c in ('Baseline','Challenge','Excluded')}
                if not groups['Baseline']:
                    messagebox.showerror('QBA', 'At least one Baseline label is required.', parent=popup)
                    return
                popup.destroy()
                self.dispatch(p, lambda: core.qba_run(files, prefix=tag,
                         baseline=groups['Baseline'], challenge=groups['Challenge'],
                         excluded=groups['Excluded']),
                         after_success=lambda z: self.save_zip(z, 'Mitchell_QBA_Results.zip'))

            ttk.Button(footer, text='Run Quiet Breathing Analysis', command=submit).pack(side='left')
            ttk.Button(footer, text='Cancel', command=popup.destroy).pack(side='left', padx=10)

        p.run_button('Classify protocols and run QBA', start)

    def make_venn(self):
        p = self.add_tab('Venn Diagrams', title='Venn Diagram Analysis',
                         explanation='Inspect Excel sheets as sets of CpG identifiers, then select 2–4 sets for comparison.',
                         extensions={'.xlsx', '.xls'}, max_count=12)
        prefix = p.entry('Output prefix', 'Venn')
        sheets = p.entry('Sheet names (; separated)', '')
        id_col = p.entry('ID/CpG column (optional)', '')
        gene_col = p.entry('Gene Name column (optional)', '')

        def inspect():
            try:
                files = p.inputs()
                tag = core.validate_stub(prefix.get().strip())
                requested = [x.strip() for x in sheets.get().split(';') if x.strip()]
                id_name, gene_name = id_col.get().strip(), gene_col.get().strip()
            except Exception as exc:
                messagebox.showerror('Venn input error', str(exc), parent=self)
                return

            def choose_sets(records):
                if len(records) < 2:
                    messagebox.showerror('Venn', 'Need at least two nonempty data sets.', parent=self)
                    return
                popup = tk.Toplevel(self)
                popup.title('Choose Venn comparison')
                popup.geometry('650x460')
                popup.transient(self)
                popup.grab_set()
                ttk.Label(popup, text='Select 2–4 sets', font=('Helvetica', 14, 'bold')).pack(anchor='w', padx=14, pady=12)
                choices = tk.Listbox(popup, selectmode=tk.MULTIPLE)
                choices.pack(fill='both', expand=True, padx=14)
                for row in records:
                    choices.insert(tk.END, f"{row['name']}  ({row['count']} identifiers)")
                choices.selection_set(0, min(1, len(records)-1))
                all_pairs = tk.BooleanVar(value=False)
                ttk.Checkbutton(popup, text='Generate every pairwise comparison among selected sets',
                                variable=all_pairs).pack(anchor='w', padx=14, pady=12)

                def submit():
                    positions = choices.curselection()
                    if not 2 <= len(positions) <= 4:
                        messagebox.showerror('Venn', 'Please select 2–4 sets.', parent=popup)
                        return
                    selection = [str(records[i]['name']) for i in positions]
                    do_all_pairs = bool(all_pairs.get())
                    popup.destroy()
                    self.dispatch(p, lambda: core.venn_run(files, selection,
                        prefix=tag, sheets=requested,
                        id_column=id_name, gene_column=gene_name, all_pairs=do_all_pairs),
                        after_success=lambda z: self.save_zip(z, 'Mitchell_Venn_Results.zip'))

                footer = ttk.Frame(popup)
                footer.pack(fill='x', padx=14, pady=8)
                ttk.Button(footer, text='Generate diagrams', command=submit).pack(side='left')
                ttk.Button(footer, text='Cancel', command=popup.destroy).pack(side='left', padx=9)

            self.dispatch(p, lambda: core.prepare_venn(files,
                  prefix=tag, sheets=requested, id_column=id_name, gene_column=gene_name),
                  after_success=choose_sets)

        p.run_button('Inspect sets and choose comparison', inspect)

    def make_manhattan(self):
        p = self.add_tab('Manhattan Plots', title='Manhattan Plot Analysis',
                         explanation='Generate chromosome-position plots using adjusted p-values and CpG labels from Excel.',
                         extensions={'.xlsx', '.xls'}, max_count=12)
        prefix = p.entry('Output prefix', 'Manhattan')
        sheets = p.entry('Sheet names (; separated)', '')
        chromosome = p.entry('Chromosome column', 'chr')
        position = p.entry('Position column', 'pos')
        adjp = p.entry('Adjusted p-value column', 'adj.P.Val')
        cpg = p.entry('CpG/point label column', 'CpG')
        cutoff = p.entry('Adjusted p threshold', '0.05')
        autosomes = p.entry('Number of autosomes', '22')
        top = p.entry('Top labels to display', '10')

        def run():
            try:
                files = p.inputs()
                tag = core.validate_stub(prefix.get().strip())
                columns = [x.get().strip() for x in (chromosome,position,adjp,cpg)]
                selected_sheets = [x.strip() for x in sheets.get().split(';') if x.strip()]
                options = {'prefix':tag, 'columns':columns, 'autosomes':int(autosomes.get()),
                           'sheets':selected_sheets, 'cutoff':float(cutoff.get()),
                           'top_labels':int(top.get())}
            except Exception as exc:
                messagebox.showerror('Manhattan input error', str(exc), parent=self)
                return
            self.dispatch(p, lambda: core.manhattan_run(files, **options),
                          after_success=lambda z: self.save_zip(z, 'Mitchell_Manhattan_Results.zip'))

        p.run_button('Generate Manhattan plots', run)

    def make_cosinor_placeholder(self):
        container = ttk.Frame(self.tabs, padding=35)
        self.tabs.add(container, text='COSINOR (later)')
        ttk.Label(container, text='COSINOR is not included in this release.',
                  font=('Helvetica', 16, 'bold')).pack(anchor='w', pady=(8, 14))
        ttk.Label(container, text='Continue developing and validating COSINOR separately. The other four programs can be used independently.',
                  wraplength=720).pack(anchor='w')


def main():
    app = MitchellApp()
    app.mainloop()


if __name__ == '__main__':
    main()
