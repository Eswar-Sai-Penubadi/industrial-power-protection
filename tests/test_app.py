import unittest

from streamlit.testing.v1 import AppTest


class UI(unittest.TestCase):
    def test_scenarios(self):
        app = AppTest.from_file("app.py", default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[3].value, "7.20 MW")
        app.radio[1].set_value("Baseline").run()
        self.assertEqual(app.metric[3].value, "0.00 MW")
        app.selectbox[0].set_value("Conveyors")
        app.radio[1].set_value("Custom")
        app.radio[0].set_value("Line-line").run()
        self.assertFalse(app.exception)
        app.checkbox[0].check().run()
        self.assertEqual(app.metric[3].value, "0.00 MW")
