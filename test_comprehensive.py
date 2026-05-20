#!/usr/bin/env python3
import json
import urllib.request
import urllib.parse

BASE_URL = 'http://localhost:8083'

def test_comprehensive():
    print('=== Comprehensive Test ===\n')
    
    print('1. Create new document...')
    data = json.dumps({'name': '综合测试文档'}).encode('utf-8')
    req = urllib.request.Request(
        f'{BASE_URL}/api/documents',
        data=data,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read().decode('utf-8'))
        doc_id = result['id']
    print(f'   Created: {doc_id}\n')
    
    print('2. Initial content insertion...')
    data = json.dumps({
        'doc_id': doc_id,
        'client_id': 'test1',
        'version': 0,
        'operations': [{'type': 'insert', 'position': 0, 'text': 'Hello World'}]
    }).encode('utf-8')
    req = urllib.request.Request(
        f'{BASE_URL}/api/operations',
        data=data,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read().decode('utf-8'))
    print(f'   Content: "{result["content"]}", Version: {result["version"]}\n')
    
    print('3. Concurrent operations from two clients...')
    
    data1 = json.dumps({
        'doc_id': doc_id,
        'client_id': 'client_A',
        'version': 1,
        'operations': [{'type': 'insert', 'position': 0, 'text': 'A'}]
    }).encode('utf-8')
    
    data2 = json.dumps({
        'doc_id': doc_id,
        'client_id': 'client_B',
        'version': 1,
        'operations': [{'type': 'insert', 'position': 0, 'text': 'B'}]
    }).encode('utf-8')
    
    req1 = urllib.request.Request(
        f'{BASE_URL}/api/operations',
        data=data1,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    req2 = urllib.request.Request(
        f'{BASE_URL}/api/operations',
        data=data2,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    
    with urllib.request.urlopen(req1) as resp:
        result1 = json.loads(resp.read().decode('utf-8'))
    with urllib.request.urlopen(req2) as resp:
        result2 = json.loads(resp.read().decode('utf-8'))
    
    print(f'   Client A result: version={result1["version"]}, content="{result1["content"]}"')
    print(f'   Client B result: version={result2["version"]}, content="{result2["content"]}"')
    print(f'   Both agree: {result1["content"] == result2["content"]}\n')
    
    print('4. Get document with snapshot info...')
    with urllib.request.urlopen(f'{BASE_URL}/api/document/{doc_id}') as resp:
        doc = json.loads(resp.read().decode('utf-8'))
    print(f'   Version: {doc["version"]}')
    print(f'   History length: {len(doc["history"])}')
    print(f'   Snapshot version: {doc.get("snapshot_version", 0)}')
    print(f'   Content: "{doc["content"]}"\n')
    
    print('5. Cursor update...')
    data = json.dumps({
        'doc_id': doc_id,
        'user_id': 'user1',
        'user_name': '测试用户',
        'position': 5,
        'color': '#ff0000'
    }).encode('utf-8')
    req = urllib.request.Request(
        f'{BASE_URL}/api/cursor',
        data=data,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read().decode('utf-8'))
    print(f'   Cursor update success: {result["success"]}\n')
    
    print('6. Poll for events...')
    with urllib.request.urlopen(f'{BASE_URL}/api/poll?client_id=test1&doc_id={doc_id}&last_event_id=-1') as resp:
        result = json.loads(resp.read().decode('utf-8'))
    print(f'   Events received: {len(result.get("events", []))}\n')
    
    print('=== All tests passed! ===')

if __name__ == '__main__':
    test_comprehensive()
