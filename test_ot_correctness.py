#!/usr/bin/env python3
import sys
sys.path.insert(0, '.')
from server import transform_op, transform_cursor, apply_op

def verify_transform(opA, opB, initial_content, description):
    content_ab = apply_op(apply_op(initial_content, opA), opB)
    opB_prime = transform_op(opA, opB)
    content_ba = apply_op(apply_op(initial_content, opB), opB_prime)
    return content_ab == content_ba, content_ab, content_ba

def test_ot_correctness():
    print('=== Testing OT Transform Correctness ===\n')
    
    content = '0123456789'
    
    test_cases = [
        ('Delete-Delete overlap 1',
         {'type': 'delete', 'position': 0, 'length': 5},
         {'type': 'delete', 'position': 3, 'length': 4}),
        
        ('Delete-Delete overlap 2',
         {'type': 'delete', 'position': 2, 'length': 3},
         {'type': 'delete', 'position': 0, 'length': 5}),
        
        ('Delete-Delete overlap 3',
         {'type': 'delete', 'position': 0, 'length': 3},
         {'type': 'delete', 'position': 2, 'length': 4}),
        
        ('Delete-Delete overlap 4',
         {'type': 'delete', 'position': 4, 'length': 3},
         {'type': 'delete', 'position': 0, 'length': 10}),
        
        ('Delete-Delete no overlap',
         {'type': 'delete', 'position': 0, 'length': 2},
         {'type': 'delete', 'position': 5, 'length': 2}),
        
        ('Delete-Insert after',
         {'type': 'delete', 'position': 2, 'length': 3},
         {'type': 'insert', 'position': 5, 'text': 'X'}),
        
        ('Delete-Insert inside',
         {'type': 'delete', 'position': 2, 'length': 5},
         {'type': 'insert', 'position': 4, 'text': 'X'}),
        
        ('Insert-Delete before',
         {'type': 'insert', 'position': 2, 'text': 'ABC'},
         {'type': 'delete', 'position': 0, 'length': 5}),
        
        ('Insert-Delete inside',
         {'type': 'insert', 'position': 2, 'text': 'ABC'},
         {'type': 'delete', 'position': 1, 'length': 2}),
        
        ('Insert-Insert same position',
         {'type': 'insert', 'position': 5, 'text': 'A'},
         {'type': 'insert', 'position': 5, 'text': 'B'}),
    ]
    
    for name, opA, opB in test_cases:
        is_correct, result_ab, result_ba = verify_transform(opA, opB, content, name)
        print(f'{name}:')
        print(f'  opA: {opA}')
        print(f'  opB: {opB}')
        print(f'  apply(opA, apply(opB)): "{result_ab}"')
        print(f'  apply(opB\', apply(opA)): "{result_ba}"')
        print(f'  Correct: {is_correct}')
        print()
    
    print('=== Cursor Transformation Tests ===\n')
    
    cursor_tests = [
        ('Inside delete range',
         {'type': 'delete', 'position': 2, 'length': 5},
         {'position': 3},
         2),
        
        ('At delete start',
         {'type': 'delete', 'position': 2, 'length': 5},
         {'position': 2},
         2),
        
        ('At delete end',
         {'type': 'delete', 'position': 2, 'length': 5},
         {'position': 7},
         2),
        
        ('Before delete',
         {'type': 'delete', 'position': 2, 'length': 5},
         {'position': 1},
         1),
        
        ('After delete',
         {'type': 'delete', 'position': 2, 'length': 5},
         {'position': 8},
         3),
        
        ('Insert before cursor',
         {'type': 'insert', 'position': 2, 'text': 'ABC'},
         {'position': 5},
         8),
        
        ('Insert after cursor',
         {'type': 'insert', 'position': 5, 'text': 'ABC'},
         {'position': 2},
         2),
    ]
    
    for name, op, cursor_in, expected_pos in cursor_tests:
        cursor = {'user_id': 'test', 'user_name': 'Test', 'color': '#ff0000', 'position': cursor_in['position']}
        result = transform_cursor(cursor, op)
        print(f'{name}:')
        print(f'  op: {op}')
        print(f'  cursor before: {cursor_in["position"]}')
        print(f'  cursor after: {result["position"]}')
        print(f'  expected: {expected_pos}')
        print(f'  Correct: {result["position"] == expected_pos}')
        print()

if __name__ == '__main__':
    test_ot_correctness()
