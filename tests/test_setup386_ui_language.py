import unittest
from unittest.mock import patch
import tkinter as tk

from xp386prep.setup386_gui import Application
from xp386prep.setup386_ui_text import diagnostic


class LanguageTests(unittest.TestCase):
    def test_nested_diagnostic_and_opaque_data(self):
        error = 'I386/NTDLL.DLL: NTDLL.DLL: tamaño fuera del perfil'
        self.assertEqual(diagnostic(error, 'English'), 'I386/NTDLL.DLL: NTDLL.DLL: size outside the supported profile')
        self.assertEqual(diagnostic(error, 'Español'), error)
        self.assertEqual(diagnostic('Lectura de salida incorrecta: /Falta ISO\n', 'English'),
                         'Output verification failed: /Falta ISO\n')

    def test_switch_while_verifying(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        root.withdraw()
        self.addCleanup(root.destroy)
        ui = Application(root)
        self.addCleanup(lambda: root.after_cancel(ui.timer))
        self.assertEqual(ui.language.get(), 'English')
        self.assertEqual(ui.create.cget('text'), 'Build ISO')
        ui.fields['kernel'].set('reference.exe')
        with patch.object(ui, 'worker'):
            ui.launch(['--verify', 'existing.iso'])
        ui.events.put(('line', 'ISO verificada: abc\n'))
        root.after_cancel(ui.timer)
        ui.pump()
        self.assertIn('ISO verified: abc', ui.log.get('1.0', 'end'))
        ui.language.set('Español')
        self.assertEqual(ui.create.cget('text'), 'Crear ISO')
        self.assertEqual(ui.status.get(), 'Comprobando…')
        self.assertTrue(ui.busy)
        self.assertEqual(ui.fields['kernel'].get(), 'reference.exe')
        self.assertIn('ISO verificada: abc', ui.log.get('1.0', 'end'))
        ui.events.put(('done', 0))
        root.after_cancel(ui.timer)
        ui.pump()
        self.assertEqual(ui.status.get(), 'ISO verificada.')
        ui.language.set('English')
        self.assertEqual(ui.status.get(), 'ISO verified.')
        self.assertFalse(ui.busy)
