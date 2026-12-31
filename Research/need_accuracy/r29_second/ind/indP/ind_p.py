"""ind_o.py ที่นับเหตุการณ์ทุกแท่งที่เงื่อนไขจริง (ตัวเลือก ONSET ของผู้เขียนเอง)"""
import importlib.util, os
s = importlib.util.spec_from_file_location("ind_o", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "indO", "ind_o.py")); M = importlib.util.module_from_spec(s); s.loader.exec_module(M); M.ONSET = False; signals = M.signals
