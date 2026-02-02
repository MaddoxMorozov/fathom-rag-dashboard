import unittest
from unittest.mock import MagicMock, patch
import os
import shutil
from src.storage import storage_manager
from src.fathom_client import fathom_client
from src.rag_engine import rag_engine

class TestFathomRAG(unittest.TestCase):
    
    def setUp(self):
        # Create a temp dir for testing
        self.test_dir = "data_test"
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
        os.makedirs(self.test_dir)
        
        # Mock settings paths temporarily
        storage_manager.transcript_dir = os.path.join(self.test_dir, "transcripts")
        os.makedirs(storage_manager.transcript_dir)
        storage_manager.state_file = os.path.join(self.test_dir, "state.json")
        storage_manager.processed_ids = set()

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_storage_save_load(self):
        r_id = "test_rec_123"
        data = {"transcript": "Hello world"}
        
        # Save
        result = storage_manager.save_transcript(r_id, data)
        self.assertTrue(result)
        
        # Check file exists
        file_path = os.path.join(storage_manager.transcript_dir, f"{r_id}.txt")
        self.assertTrue(os.path.exists(file_path))
        
        # Check content
        with open(file_path, 'r') as f:
            content = f.read()
        self.assertEqual(content, "Hello world")

    def test_storage_state(self):
        r_id = "test_rec_456"
        self.assertFalse(storage_manager.is_processed(r_id))
        
        storage_manager.mark_processed(r_id)
        self.assertTrue(storage_manager.is_processed(r_id))
        
        # Reload state to verify persistence
        new_manager = storage_manager
        new_manager.processed_ids = new_manager._load_state()
        self.assertTrue(new_manager.is_processed(r_id))

    @patch('src.fathom_client.requests.get')
    def test_fathom_client_fetch(self, mock_get):
        # Mock response
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"recordings": [{"id": "123", "title": "Test call"}]}
        mock_resp.status_code = 200
        mock_get.return_value = mock_resp
        
        recs = fathom_client.list_recordings()
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]['id'], "123")

if __name__ == '__main__':
    unittest.main()
