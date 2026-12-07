"""Blank moldings cropped from the approved faceplate, not a picture of the UI."""


def faceplate_qss(asset, dark):
    def skin(name, source, border):
        url = asset(f'receiver/shell-{name}.png')
        return f'border: solid transparent; border-width: {border}; border-image: url("{url}") {source} stretch stretch;'

    materials = '' if dark else f'''
QWidget#Page, QFrame#Header {{ background-image: url("{asset('receiver/shell-grain.png')}"); }}
QFrame#DropZone, QFrame#Card {{ {skin('tray', '55 56 43 56', '19px 21px 16px 21px')} }}
QFrame#LCD {{ {skin('screen', '34 49 40 49', '14px 19px 15px 19px')} }}
QFrame#FeedSlot {{ {skin('slot','13 42 16 42','7px 23px 9px 23px')} background:transparent; }}
'''
    return materials + '''
QLabel#Brand {font-size:32px;}
QFrame#Header QPushButton {font-size:19px;}
QFrame#DropZone QLabel#Subtitle {font-size:20px;}
QFrame#DropZone QPushButton#Primary {font-size:27px; min-width:310px;}
QToolButton#RecentsHeader {font-size:24px;}
QListWidget QLabel#RecentText {font-size:19px;}
QPushButton#Segment {text-align:center; font-size:19px;}
QPushButton#Primary {font-size:21px;}
QFrame#DropZone[dragging="true"] {border-image:none; border:3px solid #aa572b;}
'''
