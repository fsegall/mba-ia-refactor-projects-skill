from datetime import datetime, timezone
import re

VALID_STATUSES = ['pending', 'in_progress', 'done', 'cancelled']
VALID_ROLES = ['user', 'admin', 'manager']
MAX_TITLE_LENGTH = 200
MIN_TITLE_LENGTH = 3
MIN_PASSWORD_LENGTH = 4
DEFAULT_PRIORITY = 3
DEFAULT_COLOR = '#000000'
MIN_PRIORITY = 1
MAX_PRIORITY = 5


def format_date(date_obj):
    return str(date_obj) if date_obj else None


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * 100, 2)


def validate_email(email):
    return bool(re.match(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$', email))


def sanitize_string(s):
    return s.strip() if s else s


def generate_id():
    import uuid
    return str(uuid.uuid4())


def log_action(action, details=None):
    timestamp = datetime.now(timezone.utc)
    print(f"[{timestamp}] ACTION: {action}")
    if details:
        print(f"  DETAILS: {details}")


def parse_date(date_string):
    try:
        return datetime.strptime(date_string, '%Y-%m-%d')
    except ValueError:
        try:
            return datetime.strptime(date_string, '%d/%m/%Y')
        except ValueError:
            return None


def is_valid_color(color):
    return bool(color) and len(color) == 7 and color[0] == '#'


def process_task_data(data, existing_task=None):
    result = {}

    if 'title' in data:
        title = data['title']
        if not title:
            return None, 'Título não pode ser vazio'
        title = title.strip()
        if not (MIN_TITLE_LENGTH <= len(title) <= MAX_TITLE_LENGTH):
            return None, f'Título deve ter entre {MIN_TITLE_LENGTH} e {MAX_TITLE_LENGTH} caracteres'
        result['title'] = title

    if 'description' in data:
        result['description'] = data['description']

    if 'status' in data:
        if data['status'] not in VALID_STATUSES:
            return None, 'Status inválido'
        result['status'] = data['status']

    if 'priority' in data:
        try:
            p = int(data['priority'])
        except (TypeError, ValueError):
            return None, 'Prioridade inválida'
        if not (MIN_PRIORITY <= p <= MAX_PRIORITY):
            return None, f'Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}'
        result['priority'] = p

    if 'due_date' in data:
        if data['due_date']:
            parsed = parse_date(data['due_date'])
            if not parsed:
                return None, 'Data inválida'
            result['due_date'] = parsed
        else:
            result['due_date'] = None

    if 'tags' in data:
        tags = data['tags']
        result['tags'] = ','.join(tags) if isinstance(tags, list) else tags

    return result, None
