from datetime import datetime, timedelta, timezone

from flask import Blueprint, request, jsonify

from database import db
from models.task import Task
from models.user import User
from models.category import Category
from middlewares.auth import login_required, require_role, is_self_or_elevated

report_bp = Blueprint('reports', __name__)


@report_bp.route('/reports/summary', methods=['GET'])
@require_role('admin', 'manager')
def summary_report():
    total_tasks = Task.query.count()
    total_users = User.query.count()
    total_categories = Category.query.count()

    pending = Task.query.filter_by(status='pending').count()
    in_progress = Task.query.filter_by(status='in_progress').count()
    done = Task.query.filter_by(status='done').count()
    cancelled = Task.query.filter_by(status='cancelled').count()

    priority_counts = {p: Task.query.filter_by(priority=p).count() for p in range(1, 6)}

    # Antes: 1 query por usuário (N+1) para montar user_stats, além de uma varredura
    # separada de all_tasks só para overdue. Agora: 1 única varredura reaproveitada para tudo.
    all_tasks = Task.query.all()

    overdue_list = []
    tasks_by_user = {}
    for t in all_tasks:
        if t.is_overdue():
            overdue_list.append({
                'id': t.id,
                'title': t.title,
                'due_date': str(t.due_date),
                'days_overdue': (datetime.now(timezone.utc).replace(tzinfo=None) - t.due_date).days,
            })
        tasks_by_user.setdefault(t.user_id, []).append(t)

    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
    recent_tasks = Task.query.filter(Task.created_at >= seven_days_ago).count()
    recent_done = Task.query.filter(Task.status == 'done', Task.updated_at >= seven_days_ago).count()

    user_stats = []
    for u in User.query.all():
        user_tasks = tasks_by_user.get(u.id, [])
        completed = sum(1 for t in user_tasks if t.status == 'done')
        user_stats.append({
            'user_id': u.id,
            'user_name': u.name,
            'total_tasks': len(user_tasks),
            'completed_tasks': completed,
            'completion_rate': round((completed / len(user_tasks)) * 100, 2) if user_tasks else 0,
        })

    return jsonify({
        'generated_at': str(datetime.now(timezone.utc)),
        'overview': {
            'total_tasks': total_tasks,
            'total_users': total_users,
            'total_categories': total_categories,
        },
        'tasks_by_status': {
            'pending': pending, 'in_progress': in_progress, 'done': done, 'cancelled': cancelled,
        },
        'tasks_by_priority': {
            'critical': priority_counts[1], 'high': priority_counts[2], 'medium': priority_counts[3],
            'low': priority_counts[4], 'minimal': priority_counts[5],
        },
        'overdue': {'count': len(overdue_list), 'tasks': overdue_list},
        'recent_activity': {
            'tasks_created_last_7_days': recent_tasks,
            'tasks_completed_last_7_days': recent_done,
        },
        'user_productivity': user_stats,
    }), 200


@report_bp.route('/reports/user/<int:user_id>', methods=['GET'])
@login_required
def user_report(user_id):
    if not is_self_or_elevated(user_id, 'admin', 'manager'):
        return jsonify({'error': 'Permissão insuficiente'}), 403

    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'Usuário não encontrado'}), 404

    tasks = Task.query.filter_by(user_id=user_id).all()
    status_counts = {'done': 0, 'pending': 0, 'in_progress': 0, 'cancelled': 0}
    overdue = 0
    high_priority = 0

    for t in tasks:
        if t.status in status_counts:
            status_counts[t.status] += 1
        if t.priority <= 2:
            high_priority += 1
        if t.is_overdue():
            overdue += 1

    total = len(tasks)
    return jsonify({
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': total,
            **status_counts,
            'overdue': overdue,
            'high_priority': high_priority,
            'completion_rate': round((status_counts['done'] / total) * 100, 2) if total > 0 else 0,
        },
    }), 200


@report_bp.route('/categories', methods=['GET'])
@login_required
def get_categories():
    result = []
    for c in Category.query.all():
        cat_data = c.to_dict()
        cat_data['task_count'] = Task.query.filter_by(category_id=c.id).count()
        result.append(cat_data)
    return jsonify(result), 200


@report_bp.route('/categories', methods=['POST'])
@require_role('admin', 'manager')
def create_category():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Dados inválidos'}), 400

    name = data.get('name')
    if not name:
        return jsonify({'error': 'Nome é obrigatório'}), 400

    category = Category()
    category.name = name
    category.description = data.get('description', '')
    category.color = data.get('color', '#000000')

    try:
        db.session.add(category)
        db.session.commit()
        return jsonify(category.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Erro ao criar categoria: {e}'}), 500


@report_bp.route('/categories/<int:cat_id>', methods=['PUT'])
@require_role('admin', 'manager')
def update_category(cat_id):
    cat = Category.query.get(cat_id)
    if not cat:
        return jsonify({'error': 'Categoria não encontrada'}), 404

    data = request.get_json()
    if not data:
        return jsonify({'error': 'Dados inválidos'}), 400
    if 'name' in data:
        cat.name = data['name']
    if 'description' in data:
        cat.description = data['description']
    if 'color' in data:
        cat.color = data['color']

    try:
        db.session.commit()
        return jsonify(cat.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Erro ao atualizar: {e}'}), 500


@report_bp.route('/categories/<int:cat_id>', methods=['DELETE'])
@require_role('admin', 'manager')
def delete_category(cat_id):
    cat = Category.query.get(cat_id)
    if not cat:
        return jsonify({'error': 'Categoria não encontrada'}), 404

    try:
        db.session.delete(cat)
        db.session.commit()
        return jsonify({'message': 'Categoria deletada'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Erro ao deletar: {e}'}), 500
