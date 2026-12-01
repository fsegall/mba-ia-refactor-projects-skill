from datetime import datetime, timezone

from flask import Blueprint, request, jsonify

from database import db
from models.task import Task
from models.user import User
from models.category import Category
from middlewares.auth import login_required, is_self_or_elevated
from utils.helpers import process_task_data

task_bp = Blueprint('tasks', __name__)


@task_bp.route('/tasks', methods=['GET'])
@login_required
def get_tasks():
    try:
        # Antes: 1 query de User + 1 de Category POR task (N+1). joinedload traz tudo numa query.
        tasks = Task.query.options(db.joinedload(Task.user), db.joinedload(Task.category)).all()
        result = []
        for t in tasks:
            task_data = t.to_dict()
            task_data['user_name'] = t.user.name if t.user else None
            task_data['category_name'] = t.category.name if t.category else None
            result.append(task_data)
        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': f'Erro interno: {e}'}), 500


@task_bp.route('/tasks/<int:task_id>', methods=['GET'])
@login_required
def get_task(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task não encontrada'}), 404
    return jsonify(task.to_dict()), 200


@task_bp.route('/tasks', methods=['POST'])
@login_required
def create_task():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Dados inválidos'}), 400

    if not data.get('title'):
        return jsonify({'error': 'Título é obrigatório'}), 400

    validated, error = process_task_data(data)
    if error:
        return jsonify({'error': error}), 400

    user_id = data.get('user_id')
    category_id = data.get('category_id')
    if user_id and not User.query.get(user_id):
        return jsonify({'error': 'Usuário não encontrado'}), 404
    if category_id and not Category.query.get(category_id):
        return jsonify({'error': 'Categoria não encontrada'}), 404

    task = Task()
    for field, value in validated.items():
        setattr(task, field, value)
    task.user_id = user_id
    task.category_id = category_id

    try:
        db.session.add(task)
        db.session.commit()
        return jsonify(task.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Erro ao criar task: {e}'}), 500


@task_bp.route('/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task não encontrada'}), 404

    # Dona da task (user_id) pode editar a própria; task sem responsável (user_id nulo)
    # só admin/manager pode editar.
    owner_id = task.user_id if task.user_id is not None else -1
    if not is_self_or_elevated(owner_id, 'admin', 'manager'):
        return jsonify({'error': 'Permissão insuficiente'}), 403

    data = request.get_json()
    if not data:
        return jsonify({'error': 'Dados inválidos'}), 400

    validated, error = process_task_data(data, existing_task=task)
    if error:
        return jsonify({'error': error}), 400

    if 'user_id' in data:
        if data['user_id'] and not User.query.get(data['user_id']):
            return jsonify({'error': 'Usuário não encontrado'}), 404
        task.user_id = data['user_id']

    if 'category_id' in data:
        if data['category_id'] and not Category.query.get(data['category_id']):
            return jsonify({'error': 'Categoria não encontrada'}), 404
        task.category_id = data['category_id']

    for field, value in validated.items():
        setattr(task, field, value)
    task.updated_at = datetime.now(timezone.utc)

    try:
        db.session.commit()
        return jsonify(task.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Erro ao atualizar: {e}'}), 500


@task_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task não encontrada'}), 404

    owner_id = task.user_id if task.user_id is not None else -1
    if not is_self_or_elevated(owner_id, 'admin', 'manager'):
        return jsonify({'error': 'Permissão insuficiente'}), 403

    try:
        db.session.delete(task)
        db.session.commit()
        return jsonify({'message': 'Task deletada com sucesso'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Erro ao deletar: {e}'}), 500


@task_bp.route('/tasks/search', methods=['GET'])
@login_required
def search_tasks():
    query = request.args.get('q', '')
    status = request.args.get('status', '')
    priority = request.args.get('priority', '')
    user_id = request.args.get('user_id', '')

    tasks = Task.query

    if query:
        tasks = tasks.filter(
            db.or_(Task.title.like(f'%{query}%'), Task.description.like(f'%{query}%'))
        )
    if status:
        tasks = tasks.filter(Task.status == status)
    if priority:
        tasks = tasks.filter(Task.priority == int(priority))
    if user_id:
        tasks = tasks.filter(Task.user_id == int(user_id))

    return jsonify([t.to_dict() for t in tasks.all()]), 200


@task_bp.route('/tasks/stats', methods=['GET'])
@login_required
def task_stats():
    total = Task.query.count()
    pending = Task.query.filter_by(status='pending').count()
    in_progress = Task.query.filter_by(status='in_progress').count()
    done = Task.query.filter_by(status='done').count()
    cancelled = Task.query.filter_by(status='cancelled').count()
    overdue_count = sum(1 for t in Task.query.all() if t.is_overdue())

    return jsonify({
        'total': total,
        'pending': pending,
        'in_progress': in_progress,
        'done': done,
        'cancelled': cancelled,
        'overdue': overdue_count,
        'completion_rate': round((done / total) * 100, 2) if total > 0 else 0,
    }), 200
