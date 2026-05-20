#!/usr/bin/env python3
import json
import urllib.request
import urllib.parse

BASE_URL = 'http://localhost:8083'

def test_ot_transform():
    print('=== Testing OT Transform Logic ===\n')
    
    print('1. Testing Delete-Delete overlapping cases:')
    
    doc_id = create_test_doc()
    
    print('   - Case 1: opA delete(0, 5), opB delete(3, 4) [overlap, opB starts inside opA]')
    result = submit_ops(doc_id, 'client1', 0, [{'type': 'delete', 'position': 0, 'length': 5}])
    print(f'     After opA: version={result["version"]}, content="{result["content"]}"')
    
    result = submit_ops(doc_id, 'client2', 0, [{'type': 'delete', 'position': 3, 'length': 4}])
    print(f'     After opB: version={result["version"]}, content="{result["content"]}"')
    
    doc_id = create_test_doc()
    print('\n   - Case 2: opA delete(2, 3), opB delete(0, 5) [opA inside opB]')
    result = submit_ops(doc_id, 'client1', 0, [{'type': 'delete', 'position': 2, 'length': 3}])
    print(f'     After opA: version={result["version"]}, content="{result["content"]}"')
    
    result = submit_ops(doc_id, 'client2', 0, [{'type': 'delete', 'position': 0, 'length': 5}])
    print(f'     After opB: version={result["version"]}, content="{result["content"]}"')
    
    print('\n2. Testing cursor transformation with strict comparison:')
    print('   - Delete(2, 5), cursor at position 3 (inside delete range)')
    print('   - Expected: cursor moves to position 2')
    print('   - Current logic: cursor_pos > delete_start AND cursor_pos < delete_end → move to start')
    
    print('\n3. Testing history compression:')
    doc_id = create_test_doc()
    print('   - Submitting 100 operations...')
    for i in range(100):
        submit_ops(doc_id, 'client1', i, [{'type': 'insert', 'position': i, 'text': 'x'}])
    
    doc = get_document(doc_id)
    print(f'   - History length: {len(doc["history"])}, version: {doc["version"]}')
    print(f'   - Snapshot version: {doc.get("snapshot_version", 0)}')
    
    print('\n=== All tests completed ===')

def create_test_doc():
    data = json.dumps({'name': 'Test Document'}).encode('utf-8')
    req = urllib.request.Request(
        f'{BASE_URL}/api/documents',
        data=data,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read().decode('utf-8'))
        doc_id = result['id']
    
    submit_ops(doc_id, 'init', 0, [{'type': 'insert', 'position': 0, 'text': '0123456789'}])
    return doc_id

def submit_ops(doc_id, client_id, version, ops):
    data = json.dumps({
        'doc_id': doc_id,
        'client_id': client_id,
        'version': version,
        'operations': ops
    }).encode('utf-8')
    req = urllib.request.Request(
        f'{BASE_URL}/api/operations',
        data=data,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode('utf-8'))

def get_document(doc_id):
    with urllib.request.urlopen(f'{BASE_URL}/api/document/{doc_id}') as resp:
        return json.loads(resp.read().decode('utf-8'))

if __name__ == '__main__':
    test_ot_transform()
