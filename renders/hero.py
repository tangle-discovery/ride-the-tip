"""Cameras of the picture the page opened on before 24 December; page/shots.py reads V and AZ as text to lay a picture over the live machine. The pictures themselves are drawn by renders/pic.py."""
VIEW = 'wide'
AZ = 83.
V = {'wide': dict(cam=(64, 101, 304), look=(-33, 23, 143), hfov=59.5), 'tall': dict(cam=(35, 152, 296), look=(-30, -34, 98), hfov=20.8), 'open': dict(cam=(6.6, 21.8, 170), look=(-6, .5, 149.2), hfov=40)}[VIEW]
