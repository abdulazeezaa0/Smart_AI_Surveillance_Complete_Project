import cv2


def test_windows_dshow_camera_backend_is_supported():
    assert hasattr(cv2, "CAP_DSHOW")
