"""Nine-slice skins of the receiver's keys; text and events remain native Qt."""


def keycap_qss(asset, dark: bool) -> str:
    def cap(selector, image, pressed=False):
        url = asset(f'receiver/cap-{image}.png')
        return (f'{selector} {{ border: 8px solid transparent; '
                f'border-image: url("{url}") 18 18 18 18 stretch stretch; '
                f'padding: {4 if pressed else 2}px 8px 2px; }}\n')

    return (cap('QPushButton#Primary', 'red') +
            cap('QPushButton#Primary:hover', 'red-hover') +
            cap('QPushButton#Primary:pressed', 'red-pressed', True) +
            'QPushButton#Primary:focus { color: white; text-decoration: underline; }\n' +
            cap('QPushButton#Segment', 'neutral-dark' if dark else 'neutral') +
            cap('QPushButton#Segment:checked', 'selected-dark' if dark else 'selected', True))
