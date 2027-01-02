"""The list of the checks of a comparison."""


class Checks:
    def __init__(self):
        self.count = self.bad = 0

    def check(self, name, good, text=''):
        self.count += 1
        self.bad += not good
        print(f'{"ok  " if good else "BAD "} {name}: {text}')

    def end(self):
        print(f'{self.count - self.bad} of {self.count} checks agree')
        return 1 if self.bad else 0
