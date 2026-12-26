from tools.oldhindi import unicode


def test_old_font_becomes_real_hindi():
    for old, new in {"xfr osQ fu;e": "गति के नियम", "ÅtkZ": "ऊर्जा", "¯cnq": "बिंदु", "o£.kr": "वर्णित", "fl¼kar": "सिद्धांत", "Ük`a[kyk": "शृंखला", "Ïksr": "स्रोत"}.items():
        assert unicode(old) == new
