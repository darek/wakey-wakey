import unittest
from unittest.mock import patch, MagicMock
import os
import json
import main

class TestWakeyWakey(unittest.TestCase):

    def test_extract_devices_from_env(self):
        with patch.dict(os.environ, {"WAKEY_TEST_MAC": "00:11:22:33:44:55", "OTHER": "val"}):
            devices = main.extract_devices_from_env()
            self.assertEqual(devices, {"TEST": "00:11:22:33:44:55"})

    @patch("socket.socket")
    def test_wake_on_lan_valid(self, mock_socket):
        mock_sock_inst = MagicMock()
        mock_socket.return_value.__enter__.return_value = mock_sock_inst
        
        main.wake_on_lan("00:11:22:33:44:55")
        
        mock_sock_inst.sendto.assert_called_once()
        sent_data = mock_sock_inst.sendto.call_args[0][0]
        self.assertEqual(len(sent_data), 102)
        self.assertTrue(sent_data.startswith(b'\xff' * 6))

    def test_wake_on_lan_invalid(self):
        with self.assertRaises(ValueError):
            main.wake_on_lan("invalid-mac")
        with self.assertRaises(ValueError):
            main.wake_on_lan("00:11:22:33:44:GG") # Invalid hex

    @patch("main.ThreadingHTTPServer")
    @patch("main.extract_devices_from_env")
    def test_run(self, mock_extract, mock_server):
        mock_extract.return_value = {"TEST": "00:11:22:33:44:55"}
        main.run(port=9999)
        mock_server.assert_called_once()
        self.assertEqual(main.RoutedRequestHandler.devices, {"TEST": "00:11:22:33:44:55"})

class TestRequestHandler(unittest.TestCase):
    def setUp(self):
        main.RoutedRequestHandler.devices = {"OFFICE": "00:11:22:33:44:55"}
        self.handler = MagicMock(spec=main.RoutedRequestHandler)
        self.handler.devices = main.RoutedRequestHandler.devices
        # We need a more realistic setup for testing the handler class directly
        # but for now, we can test the logic by calling the methods if we mock the environment

    @patch("main.wake_on_lan")
    def test_do_POST_success(self, mock_wol):
        mock_handler = MagicMock()
        mock_handler.path = "/wol/OFFICE"
        mock_handler.devices = {"OFFICE": "00:11:22:33:44:55"}
        
        main.RoutedRequestHandler.do_POST(mock_handler)
        
        mock_wol.assert_called_with("00:11:22:33:44:55")
        mock_handler.send_response.assert_called_with(200)

    def test_do_POST_not_found(self):
        mock_handler = MagicMock()
        mock_handler.path = "/wol/UNKNOWN"
        mock_handler.devices = {"OFFICE": "00:11:22:33:44:55"}
        
        main.RoutedRequestHandler.do_POST(mock_handler)
        mock_handler.send_error.assert_called_with(404, "Machine not configured")

    def test_do_GET_ready(self):
        mock_handler = MagicMock()
        mock_handler.path = "/_ready"
        
        main.RoutedRequestHandler.do_GET(mock_handler)
        mock_handler.send_response.assert_called_with(200)

    def test_do_GET_wol_list(self):
        mock_handler = MagicMock()
        mock_handler.path = "/wol"
        mock_handler.devices = {"OFFICE": "00:11:22:33:44:55", "HOME": "AA:BB:CC:DD:EE:FF"}
        
        main.RoutedRequestHandler.do_GET(mock_handler)
        mock_handler.send_response.assert_called_with(200)
        # Check that it writes the correct JSON
        mock_handler.wfile.write.assert_called()
        written_data = mock_handler.wfile.write.call_args[0][0]
        self.assertEqual(json.loads(written_data.decode()), ["OFFICE", "HOME"])

if __name__ == "__main__":
    unittest.main()
