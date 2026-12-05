"""Extract interaction declarations and local script order from index.html."""

from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit


TAGS = {'button', 'input', 'select', 'textarea', 'menuitem', 'summary', 'a'}
ROLES = {
    'button', 'checkbox', 'combobox', 'link', 'listbox', 'menuitem',
    'menuitemcheckbox', 'menuitemradio', 'option', 'radio', 'slider',
    'spinbutton', 'switch', 'tab', 'textbox', 'treeitem',
}


class Inventory(HTMLParser):
    def __init__(self):
        super().__init__()
        self.controls = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'script' and attributes.get('src'):
            src = urlsplit(attributes['src'])
            if not src.scheme and not src.netloc:
                self.scripts.append(src.path.removeprefix('./'))
        role = attributes.get('role')
        events = {name: value for name, value in attrs if name.startswith('on')}
        if ((tag in TAGS or role in ROLES or events)
                and (attributes.keys() & {'id', 'data-action', 'role'} or events)):
            line, column = self.getpos()
            self.controls.append({
                'site': {'file': 'index.html', 'line': line, 'column': column + 1},
                'tag': tag,
                'attributes': {name: value for name, value in attrs
                               if name in {'id', 'data-action', 'role', 'type', 'aria-label', 'title', 'href'}},
                'events': events,
            })


def main():
    inventory = Inventory()
    inventory.feed(Path(sys.argv[1]).read_text(encoding='utf-8'))
    print(json.dumps({'controls': inventory.controls, 'scripts': inventory.scripts}))


if __name__ == '__main__':
    main()
