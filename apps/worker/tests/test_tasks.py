from kivo_worker.tasks import process_knowledge_item

def test_ingestion_task_is_registered():
    assert process_knowledge_item.name == "kivo.ingestion.process_knowledge_item"
