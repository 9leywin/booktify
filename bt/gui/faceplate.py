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
    # Paint the recess inside a rounded outline. Rectangular patches from the
    # concept contain their own background and leave seams at fractional DPI.
    def recess(top, face, bottom):
        return (f'border-image: none; border: 1px solid {bottom}; border-top-color: {top}; '
                f'border-radius: 17px; background: qlineargradient(x1:0,y1:0,x2:0,y2:1, '
                f'stop:0 {top}, stop:0.045 {face}, stop:0.98 {face}, stop:1 {bottom});')
    plate = recess('#302e2a', '#383732', '#514e46') if dark else recess('#bcb4a7', '#eae6df', '#f9f7f2')
    lcd = recess('#30382a', '#414938', '#545d48') if dark else recess('#969a7c', '#c4c8a9', '#dfdfcb')
    return materials + f'''QFrame#DropZone, QFrame#Panel, QFrame#Card {{ {plate} }}
QFrame#Receipt, QFrame#LCD {{ {lcd} }}''' + '''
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
