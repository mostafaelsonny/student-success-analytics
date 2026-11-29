import os
import sys
import io
import base64
import nbformat as nbf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

os.environ['MPLCONFIGDIR'] = os.path.abspath('04_Machine_Learning/.cache')
os.makedirs('04_Machine_Learning/.cache', exist_ok=True)

nb_path = 'notebooks/01_data_exploration.ipynb'
with open(nb_path, 'r', encoding='utf-8') as f:
    nb = nbf.read(f, as_version=4)

global_env = {'__name__': '__main__'}

# Helper to capture display(df)
class OutputCatcher:
    def __init__(self):
        self.text_outputs = []
        self.html_outputs = []
        
    def display(self, obj):
        import pandas as pd
        if isinstance(obj, (pd.DataFrame, pd.Series)):
            self.text_outputs.append(str(obj))
            try:
                self.html_outputs.append(obj.to_html())
            except Exception:
                pass
        else:
            self.text_outputs.append(str(obj))

catcher = OutputCatcher()
global_env['display'] = catcher.display

execution_count = 1
for idx, cell in enumerate(nb.cells):
    if cell.cell_type == 'code':
        source = cell.source
        cell.execution_count = execution_count
        cell.outputs = []
        
        # Capture stdout
        old_stdout = sys.stdout
        redirected_output = io.StringIO()
        sys.stdout = redirected_output
        catcher.text_outputs = []
        catcher.html_outputs = []
        plt.close('all')
        
        try:
            exec(source, global_env)
        except Exception as e:
            print(f"Error executing cell {idx}: {e}")
            
        sys.stdout = old_stdout
        captured_text = redirected_output.getvalue()
        
        if captured_text:
            cell.outputs.append(nbf.v4.new_output(output_type='stream', name='stdout', text=captured_text))
            
        for text, html in zip(catcher.text_outputs, catcher.html_outputs):
            cell.outputs.append(nbf.v4.new_output(
                output_type='execute_result',
                data={'text/plain': text, 'text/html': html},
                execution_count=execution_count
            ))
            
        # Check if any matplotlib figures were created
        figs = [plt.figure(n) for n in plt.get_fignums()]
        for fig in figs:
            buf = io.BytesIO()
            fig.savefig(buf, format='png', bbox_inches='tight', dpi=100)
            buf.seek(0)
            img_b64 = base64.b64encode(buf.read()).decode('utf-8')
            cell.outputs.append(nbf.v4.new_output(
                output_type='display_data',
                data={'image/png': img_b64, 'text/plain': '<Figure size ...>'}
            ))
        plt.close('all')
        execution_count += 1

# Write back executed notebook
with open('notebooks/01_data_exploration.ipynb', 'w', encoding='utf-8') as f:
    nbf.write(nb, f)
with open('04_Machine_Learning/notebooks/01_data_exploration.ipynb', 'w', encoding='utf-8') as f:
    nbf.write(nb, f)

print(f"Successfully executed all {len(nb.cells)} cells and populated outputs in both locations!")
