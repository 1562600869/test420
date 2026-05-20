#!/usr/bin/env python3
import sys
sys.path.insert(0, '.')
from server import transform_op, transform_cursor, apply_op

def test_ot_scenarios():
    print('=== Testing OT Transform Scenarios ===\n')
    
    content = '0123456789'
    
    print('Scenario 1: Client and server concurrent edits')
    print('Initial content:', content)
    print()
    
    print('Server operation: insert at position 0, text="S"')
    server_op = {'type': 'insert', 'position': 0, 'text': 'S'}
    content_after_server = apply_op(content, server_op)
    print('After server:', content_after_server)
    print()
    
    print('Client operation: insert at position 0, text="C" (based on original content)')
    client_op = {'type': 'insert', 'position': 0, 'text': 'C'}
    client_op_transformed = transform_op(server_op, client_op)
    print('Transformed client op:', client_op_transformed)
    content_final = apply_op(content_after_server, client_op_transformed)
    print('Final content:', content_final)
    print('Expected: "SC0123456789" or "CS0123456789"')
    print()
    
    print('Scenario 2: Delete-Delete overlapping')
    print('Initial content:', content)
    print()
    
    print('Server operation: delete positions 0-4 (length 5)')
    server_op = {'type': 'delete', 'position': 0, 'length': 5}
    content_after_server = apply_op(content, server_op)
    print('After server:', content_after_server)
    print()
    
    print('Client operation: delete positions 3-6 (length 4, based on original)')
    client_op = {'type': 'delete', 'position': 3, 'length': 4}
    client_op_transformed = transform_op(server_op, client_op)
    print('Transformed client op:', client_op_transformed)
    content_final = apply_op(content_after_server, client_op_transformed)
    print('Final content:', content_final)
    print('Expected: "789" (server deleted 0-4, client should delete 0-1 which were 5-6)')
    print()
    
    print('Scenario 3: Delete-Delete, client deletes before server')
    print('Initial content:', content)
    print()
    
    print('Server operation: delete positions 2-4 (length 3)')
    server_op = {'type': 'delete', 'position': 2, 'length': 3}
    content_after_server = apply_op(content, server_op)
    print('After server:', content_after_server)
    print()
    
    print('Client operation: delete positions 0-4 (length 5, based on original)')
    client_op = {'type': 'delete', 'position': 0, 'length': 5}
    client_op_transformed = transform_op(server_op, client_op)
    print('Transformed client op:', client_op_transformed)
    content_final = apply_op(content_after_server, client_op_transformed)
    print('Final content:', content_final)
    print('Expected: "89" (delete everything except last 2)')
    print()
    
    print('=== Cursor Transformation Tests ===\n')
    
    print('Delete range: positions 2-6 (length 5)')
    op = {'type': 'delete', 'position': 2, 'length': 5}
    
    test_cases = [
        (1, 1, 'Before delete range'),
        (2, 2, 'At delete start (boundary, not moved)'),
        (3, 2, 'Inside delete range (moved to start)'),
        (6, 2, 'Just before end (inside, moved to start)'),
        (7, 2, 'At delete end (boundary, moved to start)'),
        (8, 3, 'After delete range (adjusted)'),
    ]
    
    for cursor_pos, expected_pos, desc in test_cases:
        cursor = {'user_id': 'test', 'user_name': 'Test', 'color': '#ff0000', 'position': cursor_pos}
        result = transform_cursor(cursor, op)
        status = '✓' if result['position'] == expected_pos else '✗'
        print(f'{status} {desc}: cursor {cursor_pos} → {result["position"]} (expected {expected_pos})')

if __name__ == '__main__':
    test_ot_scenarios()
