#!/usr/bin/env python3
import sys
sys.path.insert(0, '.')
from server import transform_op, transform_cursor

def test_transform_op():
    print('=== Testing OT Transform Logic ===\n')
    
    print('1. Delete-Delete overlapping cases:')
    
    print('\n   Case 1: opA delete(0, 5), opB delete(3, 4)')
    print('   Content: [0,1,2,3,4,5,6,7,8,9]')
    print('   opA deletes positions 0-4, opB deletes positions 3-6')
    opA = {'type': 'delete', 'position': 0, 'length': 5}
    opB = {'type': 'delete', 'position': 3, 'length': 4}
    result = transform_op(opA, opB)
    print(f'   Result: {result}')
    print(f'   Expected: position=0, length=0 (opB completely inside opA)')
    print(f'   Match: {result["position"] == 0 and result["length"] == 0}')
    
    print('\n   Case 2: opA delete(2, 3), opB delete(0, 5)')
    print('   opA deletes positions 2-4, opB deletes positions 0-4')
    opA = {'type': 'delete', 'position': 2, 'length': 3}
    opB = {'type': 'delete', 'position': 0, 'length': 5}
    result = transform_op(opA, opB)
    print(f'   Result: {result}')
    print(f'   Expected: position=0, length=2 (opB removes opA start + extra 2 chars)')
    print(f'   Match: {result["position"] == 0 and result["length"] == 2}')
    
    print('\n   Case 3: opA delete(0, 3), opB delete(2, 4)')
    print('   opA deletes positions 0-2, opB deletes positions 2-5')
    opA = {'type': 'delete', 'position': 0, 'length': 3}
    opB = {'type': 'delete', 'position': 2, 'length': 4}
    result = transform_op(opA, opB)
    print(f'   Result: {result}')
    print(f'   Expected: position=0, length=1 (overlap 1 char, opB extra 1 char)')
    print(f'   Match: {result["position"] == 0 and result["length"] == 1}')
    
    print('\n   Case 4: opA delete(4, 3), opB delete(0, 10)')
    print('   opA deletes positions 4-6, opB deletes everything')
    opA = {'type': 'delete', 'position': 4, 'length': 3}
    opB = {'type': 'delete', 'position': 0, 'length': 10}
    result = transform_op(opA, opB)
    print(f'   Result: {result}')
    print(f'   Expected: position=0, length=7 (opB removes 7 chars not in opA)')
    print(f'   Match: {result["position"] == 0 and result["length"] == 7}')
    
    print('\n2. Delete-Insert cases:')
    print('\n   Case 5: opA delete(2, 3), opB insert(5, "X")')
    print('   opA deletes positions 2-4, opB inserts at position 5')
    opA = {'type': 'delete', 'position': 2, 'length': 3}
    opB = {'type': 'insert', 'position': 5, 'text': 'X'}
    result = transform_op(opA, opB)
    print(f'   Result: {result}')
    print(f'   Expected: position=2 (5 - 3 = 2)')
    print(f'   Match: {result["position"] == 2}')
    
    print('\n3. Insert-Delete cases:')
    print('\n   Case 6: opA insert(2, "ABC"), opB delete(0, 5)')
    print('   opA inserts at position 2, opB deletes positions 0-4')
    opA = {'type': 'insert', 'position': 2, 'text': 'ABC'}
    opB = {'type': 'delete', 'position': 0, 'length': 5}
    result = transform_op(opA, opB)
    print(f'   Result: {result}')
    print(f'   Expected: position=0, length=8 (5 + 3 = 8)')
    print(f'   Match: {result["position"] == 0 and result["length"] == 8}')
    
    print('\n4. Cursor transformation:')
    print('\n   Case 7: Delete(2, 5), cursor at position 3')
    cursor = {'user_id': 'test', 'user_name': 'Test', 'color': '#ff0000', 'position': 3}
    op = {'type': 'delete', 'position': 2, 'length': 5}
    result = transform_cursor(cursor, op)
    print(f'   Result position: {result["position"]}')
    print(f'   Expected: 2 (cursor inside delete range, moves to start)')
    print(f'   Match: {result["position"] == 2}')
    
    print('\n   Case 8: Delete(2, 5), cursor at position 2 (exact start)')
    cursor = {'user_id': 'test', 'user_name': 'Test', 'color': '#ff0000', 'position': 2}
    op = {'type': 'delete', 'position': 2, 'length': 5}
    result = transform_cursor(cursor, op)
    print(f'   Result position: {result["position"]}')
    print(f'   Expected: 2 (cursor at start, NOT moved)')
    print(f'   Match: {result["position"] == 2}')
    
    print('\n   Case 9: Delete(2, 5), cursor at position 7 (exact end)')
    cursor = {'user_id': 'test', 'user_name': 'Test', 'color': '#ff0000', 'position': 7}
    op = {'type': 'delete', 'position': 2, 'length': 5}
    result = transform_cursor(cursor, op)
    print(f'   Result position: {result["position"]}')
    print(f'   Expected: 2 (cursor at end, moved to start)')
    print(f'   Match: {result["position"] == 2}')
    
    print('\n   Case 10: Delete(2, 5), cursor at position 1 (before)')
    cursor = {'user_id': 'test', 'user_name': 'Test', 'color': '#ff0000', 'position': 1}
    op = {'type': 'delete', 'position': 2, 'length': 5}
    result = transform_cursor(cursor, op)
    print(f'   Result position: {result["position"]}')
    print(f'   Expected: 1 (cursor before delete, unchanged)')
    print(f'   Match: {result["position"] == 1}')
    
    print('\n   Case 11: Delete(2, 5), cursor at position 8 (after)')
    cursor = {'user_id': 'test', 'user_name': 'Test', 'color': '#ff0000', 'position': 8}
    op = {'type': 'delete', 'position': 2, 'length': 5}
    result = transform_cursor(cursor, op)
    print(f'   Result position: {result["position"]}')
    print(f'   Expected: 3 (8 - 5 = 3)')
    print(f'   Match: {result["position"] == 3}')
    
    print('\n=== All tests completed ===')

if __name__ == '__main__':
    test_transform_op()
