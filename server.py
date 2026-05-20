#!/usr/bin/env python3
import json
import time
import uuid
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import os

DOCUMENTS_DIR = 'documents'
if not os.path.exists(DOCUMENTS_DIR):
    os.makedirs(DOCUMENTS_DIR)

MAX_HISTORY = 1000
SNAPSHOT_THRESHOLD = 1000

documents = {}
document_lock = threading.Lock()

clients = {}
client_lock = threading.Lock()


def load_documents():
    if os.path.exists(os.path.join(DOCUMENTS_DIR, 'index.json')):
        with open(os.path.join(DOCUMENTS_DIR, 'index.json'), 'r', encoding='utf-8') as f:
            index = json.load(f)
            for doc_id, doc_info in index.items():
                doc_path = os.path.join(DOCUMENTS_DIR, f'{doc_id}.json')
                if os.path.exists(doc_path):
                    with open(doc_path, 'r', encoding='utf-8') as df:
                        doc_data = json.load(df)
                        documents[doc_id] = doc_data


def save_documents():
    index = {doc_id: {'name': doc['name'], 'created_at': doc['created_at']}
             for doc_id, doc in documents.items()}
    with open(os.path.join(DOCUMENTS_DIR, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False)
    for doc_id, doc in documents.items():
        doc_path = os.path.join(DOCUMENTS_DIR, f'{doc_id}.json')
        with open(doc_path, 'w', encoding='utf-8') as f:
            json.dump(doc, f, ensure_ascii=False)


def transform_op(op_a, op_b):
    if op_a['type'] == 'insert' and op_b['type'] == 'insert':
        if op_a['position'] <= op_b['position']:
            return {
                'type': op_b['type'],
                'position': op_b['position'] + len(op_a['text']),
                'text': op_b['text']
            }
        return op_b
    elif op_a['type'] == 'insert' and op_b['type'] == 'delete':
        if op_a['position'] <= op_b['position']:
            return {
                'type': op_b['type'],
                'position': op_b['position'] + len(op_a['text']),
                'length': op_b['length']
            }
        elif op_a['position'] >= op_b['position'] + op_b['length']:
            return op_b
        else:
            return {
                'type': op_b['type'],
                'position': op_b['position'],
                'length': op_b['length'] + len(op_a['text'])
            }
    elif op_a['type'] == 'delete' and op_b['type'] == 'insert':
        if op_a['position'] >= op_b['position']:
            return op_b
        elif op_a['position'] + op_a['length'] <= op_b['position']:
            return {
                'type': op_b['type'],
                'position': op_b['position'] - op_a['length'],
                'text': op_b['text']
            }
        else:
            return {
                'type': op_b['type'],
                'position': op_a['position'],
                'text': op_b['text']
            }
    elif op_a['type'] == 'delete' and op_b['type'] == 'delete':
        a_start = op_a['position']
        a_end = op_a['position'] + op_a['length']
        a_len = op_a['length']
        b_start = op_b['position']
        b_end = op_b['position'] + op_b['length']

        if a_end <= b_start:
            return {
                'type': op_b['type'],
                'position': b_start - a_len,
                'length': op_b['length']
            }
        elif b_end <= a_start:
            return op_b
        else:
            if b_start <= a_start:
                if b_end <= a_end:
                    return {
                        'type': op_b['type'],
                        'position': b_start,
                        'length': a_start - b_start
                    }
                else:
                    return {
                        'type': op_b['type'],
                        'position': b_start,
                        'length': b_end - b_start - a_len
                    }
            else:
                if b_end <= a_end:
                    return {
                        'type': op_b['type'],
                        'position': a_start,
                        'length': 0
                    }
                else:
                    return {
                        'type': op_b['type'],
                        'position': a_start,
                        'length': b_end - a_end
                    }
    return op_b


def transform_cursor(cursor, op):
    if op['type'] == 'insert':
        if cursor['position'] >= op['position']:
            return {
                'user_id': cursor['user_id'],
                'user_name': cursor['user_name'],
                'color': cursor['color'],
                'position': cursor['position'] + len(op['text'])
            }
    elif op['type'] == 'delete':
        if cursor['position'] >= op['position'] + op['length']:
            return {
                'user_id': cursor['user_id'],
                'user_name': cursor['user_name'],
                'color': cursor['color'],
                'position': cursor['position'] - op['length']
            }
        elif cursor['position'] > op['position'] and cursor['position'] < op['position'] + op['length']:
            return {
                'user_id': cursor['user_id'],
                'user_name': cursor['user_name'],
                'color': cursor['color'],
                'position': op['position']
            }
    return cursor


def apply_op(content, op):
    if op['type'] == 'insert':
        return content[:op['position']] + op['text'] + content[op['position']:]
    elif op['type'] == 'delete':
        return content[:op['position']] + content[op['position'] + op['length']:]
    return content


def compress_history(doc):
    if len(doc['history']) <= MAX_HISTORY:
        return

    old_history = doc['history']
    keep_count = MAX_HISTORY
    compress_count = len(old_history) - keep_count

    snapshot_content = doc.get('snapshot_content', '')
    current_version = doc.get('snapshot_version', 0)

    for i in range(compress_count):
        op = old_history[i]['operation']
        snapshot_content = apply_op(snapshot_content, op)
        current_version += 1

    doc['snapshot_version'] = current_version
    doc['snapshot_content'] = snapshot_content
    doc['history'] = old_history[compress_count:]

    for i, entry in enumerate(doc['history']):
        entry['version'] = current_version + i


class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/':
            self.serve_file('index.html', 'text/html; charset=utf-8')
        elif path.startswith('/static/'):
            file_path = path[1:]
            if file_path.endswith('.js'):
                self.serve_file(file_path, 'application/javascript; charset=utf-8')
            elif file_path.endswith('.css'):
                self.serve_file(file_path, 'text/css; charset=utf-8')
            else:
                self.send_error(404)
        elif path == '/api/documents':
            self.handle_list_documents()
        elif path == '/api/poll':
            self.handle_poll()
        elif path.startswith('/api/document/'):
            doc_id = path.split('/')[-1]
            self.handle_get_document(doc_id)
        else:
            self.send_error(404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/api/documents':
            self.handle_create_document()
        elif path == '/api/operations':
            self.handle_submit_operation()
        elif path == '/api/cursor':
            self.handle_cursor_update()
        elif path == '/api/rollback':
            self.handle_rollback()
        elif path.startswith('/api/document/'):
            parts = path.split('/')
            doc_id = parts[-2] if len(parts) >= 3 else None
            action = parts[-1] if len(parts) >= 3 else None
            if action == 'rename':
                self.handle_rename_document(doc_id)
            else:
                self.send_error(404)
        else:
            self.send_error(404)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path.startswith('/api/document/'):
            doc_id = path.split('/')[-1]
            self.handle_delete_document(doc_id)
        else:
            self.send_error(404)

    def serve_file(self, file_path, content_type):
        if os.path.exists(file_path):
            with open(file_path, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', len(content))
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()
            self.wfile.write(content)
        else:
            self.send_error(404)

    def handle_list_documents(self):
        with document_lock:
            doc_list = []
            for doc_id, doc in documents.items():
                doc_list.append({
                    'id': doc_id,
                    'name': doc['name'],
                    'version': doc['version'],
                    'created_at': doc['created_at'],
                    'content_length': len(doc['content']),
                    'users': list(doc.get('cursors', {}).keys())
                })
        self.send_json_response({'documents': doc_list})

    def handle_get_document(self, doc_id):
        with document_lock:
            if doc_id in documents:
                doc = documents[doc_id]
                response = {
                    'id': doc_id,
                    'name': doc['name'],
                    'content': doc['content'],
                    'version': doc['version'],
                    'history': doc.get('history', []),
                    'created_at': doc['created_at'],
                    'snapshot_version': doc.get('snapshot_version', 0),
                    'snapshot_content': doc.get('snapshot_content', '')
                }
                self.send_json_response(response)
            else:
                self.send_json_response({'error': 'Document not found'}, 404)

    def handle_create_document(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        data = json.loads(body)
        name = data.get('name', 'Untitled Document')
        doc_id = str(uuid.uuid4())

        with document_lock:
            documents[doc_id] = {
                'id': doc_id,
                'name': name,
                'content': '',
                'version': 0,
                'history': [],
                'cursors': {},
                'pending_events': [],
                'created_at': int(time.time() * 1000),
                'snapshot_version': 0,
                'snapshot_content': ''
            }
            save_documents()

        self.send_json_response({'id': doc_id, 'name': name})

    def handle_rename_document(self, doc_id):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        data = json.loads(body)
        new_name = data.get('name', '')

        with document_lock:
            if doc_id in documents:
                documents[doc_id]['name'] = new_name
                save_documents()
                self.broadcast_event(doc_id, {
                    'type': 'document_renamed',
                    'doc_id': doc_id,
                    'name': new_name
                })
                self.send_json_response({'success': True})
            else:
                self.send_json_response({'error': 'Document not found'}, 404)

    def handle_delete_document(self, doc_id):
        with document_lock:
            if doc_id in documents:
                del documents[doc_id]
                save_documents()
                doc_path = os.path.join(DOCUMENTS_DIR, f'{doc_id}.json')
                if os.path.exists(doc_path):
                    os.remove(doc_path)
                self.send_json_response({'success': True})
            else:
                self.send_json_response({'error': 'Document not found'}, 404)

    def handle_submit_operation(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        data = json.loads(body)

        doc_id = data['doc_id']
        client_id = data['client_id']
        client_version = data['version']
        ops = data['operations']

        with document_lock:
            if doc_id not in documents:
                self.send_json_response({'error': 'Document not found'}, 404)
                return

            doc = documents[doc_id]
            server_version = doc['version']

            current_ops = ops[:]
            new_content = doc['content']

            if client_version < server_version:
                version_diff = server_version - client_version
                snapshot_version = doc.get('snapshot_version', 0)

                if version_diff > SNAPSHOT_THRESHOLD and client_version <= snapshot_version:
                    for i in range(snapshot_version, server_version):
                        history_idx = i - snapshot_version
                        if history_idx >= 0 and history_idx < len(doc['history']):
                            history_op = doc['history'][history_idx]
                            for j in range(len(current_ops)):
                                current_ops[j] = transform_op(history_op['operation'], current_ops[j])
                else:
                    for i in range(client_version, server_version):
                        history_idx = i
                        if 'snapshot_version' in doc:
                            history_idx = i - doc['snapshot_version']
                        if history_idx >= 0 and history_idx < len(doc['history']):
                            history_op = doc['history'][history_idx]
                            for j in range(len(current_ops)):
                                current_ops[j] = transform_op(history_op['operation'], current_ops[j])

            for op in current_ops:
                if op.get('length', 1) > 0 or op.get('text', ''):
                    new_content = apply_op(new_content, op)
                history_entry = {
                    'version': doc['version'],
                    'operation': op,
                    'client_id': client_id,
                    'timestamp': int(time.time() * 1000)
                }
                doc['history'].append(history_entry)
                doc['version'] += 1

            doc['content'] = new_content

            for user_id, cursor in doc.get('cursors', {}).items():
                if user_id != client_id:
                    for op in current_ops:
                        if op.get('length', 1) > 0 or op.get('text', ''):
                            doc['cursors'][user_id] = transform_cursor(cursor, op)

            for op in current_ops:
                if op.get('length', 1) > 0 or op.get('text', ''):
                    self.broadcast_event(doc_id, {
                        'type': 'operation',
                        'doc_id': doc_id,
                        'operation': op,
                        'version': doc['version'],
                        'client_id': client_id
                    })

            if len(doc['history']) > MAX_HISTORY * 2:
                compress_history(doc)

            save_documents()

        self.send_json_response({
            'success': True,
            'version': doc['version'],
            'content': doc['content']
        })

    def handle_cursor_update(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        data = json.loads(body)

        doc_id = data['doc_id']
        user_id = data['user_id']
        user_name = data.get('user_name', 'Anonymous')
        position = data['position']
        color = data.get('color', '#000000')

        with document_lock:
            if doc_id in documents:
                doc = documents[doc_id]
                doc['cursors'][user_id] = {
                    'user_id': user_id,
                    'user_name': user_name,
                    'color': color,
                    'position': position
                }
                self.broadcast_event(doc_id, {
                    'type': 'cursor_update',
                    'doc_id': doc_id,
                    'cursor': doc['cursors'][user_id]
                })
        self.send_json_response({'success': True})

    def handle_poll(self):
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        client_id = query.get('client_id', [None])[0]
        doc_id = query.get('doc_id', [None])[0]
        last_event_id = int(query.get('last_event_id', [-1])[0])

        if not client_id:
            self.send_json_response({'error': 'client_id required'}, 400)
            return

        with client_lock:
            if client_id not in clients:
                clients[client_id] = {
                    'last_seen': time.time(),
                    'events': []
                }
            clients[client_id]['last_seen'] = time.time()

        with document_lock:
            if doc_id and doc_id in documents:
                events = []
                for event in documents[doc_id].get('pending_events', []):
                    if event['event_id'] > last_event_id:
                        events.append(event)
                if events:
                    self.send_json_response({'events': events})
                    return

        self.send_json_response({'events': []})

    def handle_rollback(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        data = json.loads(body)

        doc_id = data['doc_id']
        target_version = data['version']

        with document_lock:
            if doc_id not in documents:
                self.send_json_response({'error': 'Document not found'}, 404)
                return

            doc = documents[doc_id]
            if target_version < 0 or target_version > len(doc['history']):
                self.send_json_response({'error': 'Invalid version'}, 400)
                return

            new_content = ''
            for i in range(target_version):
                new_content = apply_op(new_content, doc['history'][i]['operation'])

            doc['content'] = new_content
            doc['version'] = target_version
            doc['history'] = doc['history'][:target_version]

            self.broadcast_event(doc_id, {
                'type': 'rollback',
                'doc_id': doc_id,
                'version': target_version,
                'content': new_content
            })

            save_documents()

        self.send_json_response({
            'success': True,
            'version': target_version,
            'content': new_content
        })

    def broadcast_event(self, doc_id, event):
        if doc_id in documents:
            if 'pending_events' not in documents[doc_id]:
                documents[doc_id]['pending_events'] = []
            event_id = len(documents[doc_id]['pending_events'])
            event['event_id'] = event_id
            event['timestamp'] = int(time.time() * 1000)
            documents[doc_id]['pending_events'].append(event)

            if len(documents[doc_id]['pending_events']) > 1000:
                documents[doc_id]['pending_events'] = documents[doc_id]['pending_events'][-500:]

    def send_json_response(self, data, status=200):
        content = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', len(content))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format, *args):
        pass


def cleanup_clients():
    while True:
        time.sleep(30)
        with client_lock:
            now = time.time()
            to_remove = [cid for cid, c in clients.items() if now - c['last_seen'] > 60]
            for cid in to_remove:
                del clients[cid]


def main():
    load_documents()
    port = 8083
    print(f'Starting server on http://localhost:{port}')
    server = HTTPServer(('0.0.0.0', port), RequestHandler)
    cleanup_thread = threading.Thread(target=cleanup_clients, daemon=True)
    cleanup_thread.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nShutting down...')
        save_documents()
        server.shutdown()


if __name__ == '__main__':
    main()
