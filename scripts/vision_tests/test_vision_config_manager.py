"""The camera tool keeps the operator's resolution/fps/format for a camera that is already configured (v2.2.4)."""
import importlib.machinery, importlib.util, os, sys, types
from configparser import ConfigParser
sys.dont_write_bytecode = True
def load(path):
    l = importlib.machinery.SourceFileLoader('v', path); m = types.ModuleType('v'); m.__file__ = path; l.exec_module(m); return m
A, B = 'usbcam-aaaa0001-1-i00', 'usbcam-bbbb0002-1-i00'
def run(path, tmp, conf, dev, cid, mode=('1920x1080', '30', 'MJPG'), sec=None, sid=None):
    m = load(path); f = tmp / 'c.conf'; f.write_text(conf); m.CONFIG_FILE = str(f); did = []
    m.validate_device = lambda d: None; m.get_current_mode_safe = lambda d: mode; m.control_service = did.append
    m.staging_path = lambda p: str(tmp / 's'); m.root_write = lambda a, b: os.replace(a, b)
    m.edit_camera_config(dev, sec, cid, sid); c = ConfigParser(); c.read(f); assert did == ['restart']; return c
NEW = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../System_files/usr/local/bin/vision_config_manager')
C = f'[general]\nrtp_ip = 127.0.0.1\nrtp_port = 5602\n[primary]\ncamera_name = /dev/video0\nresolution = 640x360\nbitrate = 2000K\nfps = 15\nformat = MJPG\ncamera_id = {A}\n'
def test_same_camera_keeps_the_choice(tmp_path):
    p = run(NEW, tmp_path, C, '/dev/video0', A)['primary']; assert (p['resolution'], p['fps'], p['format'], p['bitrate'], p['camera_id']) == ('640x360', '15', 'MJPG', '2000K', A)
def test_same_camera_under_another_number(tmp_path):
    p = run(NEW, tmp_path, C, '/dev/video8', A)['primary']; assert (p['resolution'], p['camera_name']) == ('640x360', '/dev/video8')
def test_another_camera_is_probed(tmp_path):
    p = run(NEW, tmp_path, C, '/dev/video0', B, ('1280x720', '30', 'YUYV'))['primary']; assert (p['resolution'], p['format'], p['camera_id']) == ('1280x720', 'YUYV', B)
def test_missing_or_empty_is_filled(tmp_path):
    assert run(NEW, tmp_path, C.replace('resolution = 640x360\n', ''), '/dev/video0', A)['primary']['resolution'] == '1920x1080'
    assert run(NEW, tmp_path, '[primary]\n', '/dev/video0', A)['primary']['resolution'] == '1920x1080'
def test_old_conf_without_id(tmp_path):
    c = C.replace(f'camera_id = {A}\n', ''); assert run(NEW, tmp_path, c, '/dev/video0', A)['primary']['resolution'] == '640x360'
    assert run(NEW, tmp_path, c, '/dev/video2', B)['primary']['resolution'] == '1920x1080'
def test_second_camera(tmp_path):
    s = C + f'[secondary]\ncamera_name = /dev/video2\nresolution = 320x240\nfps = 30\nformat = MJPG\ncamera_id = {B}\n'
    c = run(NEW, tmp_path, s, '/dev/video0', A, sec='/dev/video2', sid=B); assert c['secondary']['resolution'] == '320x240' and c['primary']['resolution'] == '640x360'
    assert not run(NEW, tmp_path, s, '/dev/video0', A).has_section('secondary')
