import os
import uuid
from flask import render_template, redirect, url_for, flash, request, send_file, abort
from flask_login import login_user, logout_user, login_required, current_user
from functools import wraps
from app import app
from database import (
    create_user, get_user_by_username, verify_password, get_all_soldiers, get_all_users,
    create_resource, get_all_resources, get_resource_by_id, update_resource, delete_resource,
    create_mission, get_all_missions, get_missions_for_soldier, get_mission_by_id, update_mission, delete_mission,
    create_equipment, get_all_equipment, get_equipment_for_soldier, get_equipment_by_id, update_equipment, delete_equipment,
    create_document, get_all_documents, get_documents_for_clearance, get_document_by_id, delete_document,
    create_message, get_messages_for_user, get_sent_messages, get_message_by_id, mark_message_read,
    log_access, get_all_access_logs, get_access_logs_for_user,
    create_allocation, get_all_allocations, get_allocations_for_soldier, update_allocation, delete_allocation,
    search_resources, search_documents, search_equipment, search_missions,
    create_notification, get_notifications_for_user, mark_notification_read, mark_all_notifications_read, get_unread_notification_count,
    create_document_version, get_document_versions, get_document_version_by_id, update_document,
    get_resource_analytics, get_mission_analytics, get_equipment_analytics
)
from encryption import encrypt_file, decrypt_file, encrypt_message, decrypt_message
from io import BytesIO

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Access denied. Administrator privileges required.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def soldier_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_soldier():
            flash('Access denied. Soldier privileges required.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.is_admin():
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('soldier_dashboard'))
    return render_template('index.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        role = request.form.get('role', 'soldier')
        full_name = request.form.get('full_name', '').strip()
        rank = request.form.get('rank', '').strip()
        unit = request.form.get('unit', '').strip()
        service_number = request.form.get('service_number', '').strip()
        clearance_level = request.form.get('clearance_level', 'unclassified')
        
        if not all([username, email, password, full_name, rank, unit, service_number]):
            flash('All fields are required.', 'danger')
            return render_template('auth/signup.html')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/signup.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('auth/signup.html')
        
        user = create_user(username, email, password, role, full_name, rank, unit, service_number, clearance_level)
        if user:
            log_access(user.id, user.username, 'signup', 'user', user.id, f'New {role} account created')
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Username or email already exists.', 'danger')
    
    return render_template('auth/signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        user = get_user_by_username(username)
        if user and verify_password(user, password):
            login_user(user)
            log_access(user.id, user.username, 'login', 'session', user.id, f'{user.role} logged in')
            flash(f'Welcome back, {user.full_name}!', 'success')
            
            if user.is_admin():
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('soldier_dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    
    return render_template('auth/login.html')

@app.route('/logout')
@login_required
def logout():
    log_access(current_user.id, current_user.username, 'logout', 'session', current_user.id, f'{current_user.role} logged out')
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    resources = get_all_resources()
    soldiers = get_all_soldiers()
    missions = get_all_missions()
    equipment = get_all_equipment()
    recent_logs = get_all_access_logs()[:10]
    
    stats = {
        'total_resources': len(resources),
        'total_soldiers': len(soldiers),
        'active_missions': len([m for m in missions if m.get('status') == 'active']),
        'total_equipment': len(equipment)
    }
    
    return render_template('admin/dashboard.html', stats=stats, recent_logs=recent_logs)

@app.route('/admin/resources', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_resources():
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'create':
            name = request.form.get('name', '').strip()
            category = request.form.get('category', '').strip()
            quantity = int(request.form.get('quantity', 0))
            status = request.form.get('status', 'available')
            description = request.form.get('description', '').strip()
            
            if name and category:
                resource = create_resource(name, category, quantity, status, description, current_user.id)
                log_access(current_user.id, current_user.username, 'create', 'resource', resource['id'], f'Created resource: {name}')
                flash('Resource created successfully.', 'success')
            else:
                flash('Name and category are required.', 'danger')
        
        elif action == 'update':
            resource_id = request.form.get('resource_id')
            updates = {
                'name': request.form.get('name', '').strip(),
                'category': request.form.get('category', '').strip(),
                'quantity': int(request.form.get('quantity', 0)),
                'status': request.form.get('status', 'available'),
                'description': request.form.get('description', '').strip()
            }
            update_resource(resource_id, updates)
            log_access(current_user.id, current_user.username, 'update', 'resource', resource_id, f'Updated resource')
            flash('Resource updated successfully.', 'success')
        
        elif action == 'delete':
            resource_id = request.form.get('resource_id')
            delete_resource(resource_id)
            log_access(current_user.id, current_user.username, 'delete', 'resource', resource_id, 'Deleted resource')
            flash('Resource deleted successfully.', 'success')
        
        return redirect(url_for('admin_resources'))
    
    search_term = request.args.get('search', '').strip()
    filter_category = request.args.get('category', '')
    filter_status = request.args.get('status', '')
    
    if search_term or filter_category or filter_status:
        resources = search_resources(
            search_term=search_term if search_term else None,
            category=filter_category if filter_category else None,
            status=filter_status if filter_status else None
        )
    else:
        resources = get_all_resources()
    
    soldiers = get_all_soldiers()
    return render_template('admin/resources.html', resources=resources, soldiers=soldiers,
                          search_term=search_term, filter_category=filter_category, filter_status=filter_status)

@app.route('/admin/allocate', methods=['POST'])
@login_required
@admin_required
def admin_allocate():
    resource_id = request.form.get('resource_id')
    soldier_id = request.form.get('soldier_id')
    quantity = int(request.form.get('quantity', 1))
    notes = request.form.get('notes', '').strip()
    
    resource = get_resource_by_id(resource_id)
    soldiers = get_all_soldiers()
    soldier = next((s for s in soldiers if s.id == soldier_id), None)
    
    if resource and soldier:
        current_qty = resource.get('quantity', 0)
        if quantity > current_qty:
            flash(f'Insufficient quantity. Only {current_qty} units of {resource["name"]} available.', 'danger')
            return redirect(url_for('admin_resources'))
        
        new_qty = current_qty - quantity
        new_status = 'depleted' if new_qty == 0 else resource.get('status', 'available')
        update_resource(resource_id, {'quantity': new_qty, 'status': new_status})
        
        allocation = create_allocation(
            resource_id, resource['name'],
            soldier_id, soldier.full_name,
            quantity, current_user.id, notes
        )
        log_access(current_user.id, current_user.username, 'allocate', 'resource', resource_id, 
                   f'Allocated {quantity} x {resource["name"]} to {soldier.full_name}')
        
        create_notification(
            soldier_id, 'resource_assignment', 
            'New Resource Assignment',
            f'You have been assigned {quantity}x {resource["name"]}. Notes: {notes or "None"}',
            allocation['id']
        )
        
        flash(f'Resource allocated to {soldier.full_name} successfully.', 'success')
    else:
        flash('Invalid resource or soldier.', 'danger')
    
    return redirect(url_for('admin_resources'))

@app.route('/admin/bulk-allocate', methods=['POST'])
@login_required
@admin_required
def admin_bulk_allocate():
    resource_ids = request.form.getlist('resource_ids')
    soldier_id = request.form.get('soldier_id')
    quantity = int(request.form.get('quantity', 1))
    notes = request.form.get('notes', '').strip()
    
    if not resource_ids:
        flash('No resources selected for allocation.', 'danger')
        return redirect(url_for('admin_resources'))
    
    soldiers = get_all_soldiers()
    soldier = next((s for s in soldiers if s.id == soldier_id), None)
    
    if not soldier:
        flash('Invalid soldier selected.', 'danger')
        return redirect(url_for('admin_resources'))
    
    allocated_count = 0
    skipped_count = 0
    resource_names = []
    
    for resource_id in resource_ids:
        resource = get_resource_by_id(resource_id)
        if resource:
            current_qty = resource.get('quantity', 0)
            if quantity > current_qty:
                skipped_count += 1
                log_access(current_user.id, current_user.username, 'bulk_allocate_skipped', 'resource', resource_id,
                           f'Skipped bulk allocation of {resource["name"]}: insufficient quantity ({current_qty} available, {quantity} requested)')
                continue
            
            new_qty = current_qty - quantity
            new_status = 'depleted' if new_qty == 0 else resource.get('status', 'available')
            update_resource(resource_id, {'quantity': new_qty, 'status': new_status})
            
            allocation = create_allocation(
                resource_id, resource['name'],
                soldier_id, soldier.full_name,
                quantity, current_user.id, notes
            )
            resource_names.append(resource['name'])
            allocated_count += 1
            log_access(current_user.id, current_user.username, 'bulk_allocate', 'resource', resource_id,
                       f'Bulk allocated {quantity}x {resource["name"]} to {soldier.full_name}')
    
    if allocated_count > 0:
        create_notification(
            soldier_id, 'resource_assignment',
            'Bulk Resource Assignment',
            f'You have been assigned {allocated_count} resource(s): {", ".join(resource_names[:3])}{"..." if len(resource_names) > 3 else ""}. Quantity each: {quantity}. Notes: {notes or "None"}',
            None
        )
        if skipped_count > 0:
            flash(f'Allocated {allocated_count} resource(s) to {soldier.full_name}. {skipped_count} resource(s) skipped due to insufficient quantity.', 'warning')
        else:
            flash(f'Successfully allocated {allocated_count} resource(s) to {soldier.full_name}.', 'success')
    else:
        if skipped_count > 0:
            flash(f'No resources were allocated. {skipped_count} resource(s) had insufficient quantity.', 'danger')
        else:
            flash('No resources were allocated.', 'warning')
    
    return redirect(url_for('admin_resources'))

@app.route('/admin/bulk-status', methods=['POST'])
@login_required
@admin_required
def admin_bulk_status():
    resource_ids = request.form.getlist('resource_ids')
    new_status = request.form.get('status')
    
    if not resource_ids:
        flash('No resources selected for status update.', 'danger')
        return redirect(url_for('admin_resources'))
    
    if not new_status:
        flash('No status selected.', 'danger')
        return redirect(url_for('admin_resources'))
    
    updated_count = 0
    for resource_id in resource_ids:
        resource = get_resource_by_id(resource_id)
        if resource:
            update_resource(resource_id, {'status': new_status})
            updated_count += 1
            log_access(current_user.id, current_user.username, 'bulk_status_update', 'resource', resource_id,
                       f'Bulk updated status to {new_status}')
    
    flash(f'Successfully updated status of {updated_count} resource(s) to "{new_status}".', 'success')
    return redirect(url_for('admin_resources'))

@app.route('/admin/bulk-delete', methods=['POST'])
@login_required
@admin_required
def admin_bulk_delete():
    resource_ids = request.form.getlist('resource_ids')
    
    if not resource_ids:
        flash('No resources selected for deletion.', 'danger')
        return redirect(url_for('admin_resources'))
    
    deleted_count = 0
    for resource_id in resource_ids:
        resource = get_resource_by_id(resource_id)
        if resource:
            delete_resource(resource_id)
            deleted_count += 1
            log_access(current_user.id, current_user.username, 'bulk_delete', 'resource', resource_id,
                       f'Bulk deleted resource: {resource["name"]}')
    
    flash(f'Successfully deleted {deleted_count} resource(s).', 'success')
    return redirect(url_for('admin_resources'))

@app.route('/admin/personnel', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_personnel():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update_clearance':
            from database import users_table
            from tinydb import Query
            user_id = request.form.get('user_id')
            new_clearance = request.form.get('clearance_level')
            User_query = Query()
            users_table.update({'clearance_level': new_clearance}, User_query.id == user_id)
            log_access(current_user.id, current_user.username, 'update', 'user', user_id, f'Updated clearance level to {new_clearance}')
            flash('Clearance level updated successfully.', 'success')
        return redirect(url_for('admin_personnel'))
    
    all_users = get_all_users()
    soldiers = [u for u in all_users if u.role == 'soldier']
    admins = [u for u in all_users if u.role == 'admin']
    return render_template('admin/personnel.html', soldiers=soldiers, admins=admins)

@app.route('/admin/missions', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_missions():
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'create':
            name = request.form.get('name', '').strip()
            objective = request.form.get('objective', '').strip()
            status = request.form.get('status', 'planning')
            priority = request.form.get('priority', 'medium')
            start_date = request.form.get('start_date', '')
            end_date = request.form.get('end_date', '')
            assigned_soldiers = request.form.getlist('assigned_soldiers')
            
            if name and objective:
                mission = create_mission(name, objective, status, priority, start_date, end_date, assigned_soldiers, current_user.id)
                log_access(current_user.id, current_user.username, 'create', 'mission', mission['id'], f'Created mission: {name}')
                
                for soldier_id in assigned_soldiers:
                    create_notification(
                        soldier_id, 'mission_assignment',
                        'New Mission Assignment',
                        f'You have been assigned to mission: {name}. Priority: {priority.upper()}. Status: {status}.',
                        mission['id']
                    )
                
                flash('Mission created successfully.', 'success')
            else:
                flash('Name and objective are required.', 'danger')
        
        elif action == 'update':
            mission_id = request.form.get('mission_id')
            old_mission = get_mission_by_id(mission_id)
            updates = {
                'name': request.form.get('name', '').strip(),
                'objective': request.form.get('objective', '').strip(),
                'status': request.form.get('status', 'planning'),
                'priority': request.form.get('priority', 'medium'),
                'start_date': request.form.get('start_date', ''),
                'end_date': request.form.get('end_date', ''),
                'assigned_soldiers': request.form.getlist('assigned_soldiers')
            }
            update_mission(mission_id, updates)
            log_access(current_user.id, current_user.username, 'update', 'mission', mission_id, 'Updated mission')
            
            old_soldiers = set(old_mission.get('assigned_soldiers', []) if old_mission else [])
            new_soldiers = set(updates['assigned_soldiers'])
            newly_assigned = new_soldiers - old_soldiers
            
            for soldier_id in newly_assigned:
                create_notification(
                    soldier_id, 'mission_assignment',
                    'New Mission Assignment',
                    f'You have been assigned to mission: {updates["name"]}. Priority: {updates["priority"].upper()}.',
                    mission_id
                )
            
            for soldier_id in new_soldiers:
                if soldier_id in old_soldiers:
                    create_notification(
                        soldier_id, 'mission_update',
                        'Mission Updated',
                        f'Mission "{updates["name"]}" has been updated. Status: {updates["status"].upper()}.',
                        mission_id
                    )
            
            flash('Mission updated successfully.', 'success')
        
        elif action == 'delete':
            mission_id = request.form.get('mission_id')
            delete_mission(mission_id)
            log_access(current_user.id, current_user.username, 'delete', 'mission', mission_id, 'Deleted mission')
            flash('Mission deleted successfully.', 'success')
        
        return redirect(url_for('admin_missions'))
    
    search_term = request.args.get('search', '').strip()
    filter_status = request.args.get('status', '')
    filter_priority = request.args.get('priority', '')
    
    if search_term or filter_status or filter_priority:
        missions = search_missions(
            search_term=search_term if search_term else None,
            status=filter_status if filter_status else None,
            priority=filter_priority if filter_priority else None
        )
    else:
        missions = get_all_missions()
    
    soldiers = get_all_soldiers()
    return render_template('admin/missions.html', missions=missions, soldiers=soldiers,
                          search_term=search_term, filter_status=filter_status, filter_priority=filter_priority)

@app.route('/admin/equipment', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_equipment():
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'create':
            name = request.form.get('name', '').strip()
            equipment_type = request.form.get('equipment_type', '').strip()
            serial_number = request.form.get('serial_number', '').strip()
            status = request.form.get('status', 'available')
            condition = request.form.get('condition', 'good')
            location = request.form.get('location', '').strip()
            assigned_to = request.form.get('assigned_to', '')
            
            if name and equipment_type and serial_number:
                equipment = create_equipment(name, equipment_type, serial_number, status, condition, location, assigned_to)
                log_access(current_user.id, current_user.username, 'create', 'equipment', equipment['id'], f'Created equipment: {name}')
                
                if assigned_to:
                    create_notification(
                        assigned_to, 'equipment_assignment',
                        'Equipment Assigned',
                        f'You have been assigned equipment: {name} ({equipment_type}). Serial: {serial_number}.',
                        equipment['id']
                    )
                
                flash('Equipment added successfully.', 'success')
            else:
                flash('Name, type, and serial number are required.', 'danger')
        
        elif action == 'update':
            equipment_id = request.form.get('equipment_id')
            old_equipment = get_equipment_by_id(equipment_id)
            old_assigned = old_equipment.get('assigned_to', '') if old_equipment else ''
            
            updates = {
                'name': request.form.get('name', '').strip(),
                'equipment_type': request.form.get('equipment_type', '').strip(),
                'serial_number': request.form.get('serial_number', '').strip(),
                'status': request.form.get('status', 'available'),
                'condition': request.form.get('condition', 'good'),
                'location': request.form.get('location', '').strip(),
                'assigned_to': request.form.get('assigned_to', '')
            }
            update_equipment(equipment_id, updates)
            log_access(current_user.id, current_user.username, 'update', 'equipment', equipment_id, 'Updated equipment')
            
            if updates['assigned_to'] and updates['assigned_to'] != old_assigned:
                create_notification(
                    updates['assigned_to'], 'equipment_assignment',
                    'Equipment Assigned',
                    f'You have been assigned equipment: {updates["name"]} ({updates["equipment_type"]}).',
                    equipment_id
                )
            
            flash('Equipment updated successfully.', 'success')
        
        elif action == 'delete':
            equipment_id = request.form.get('equipment_id')
            delete_equipment(equipment_id)
            log_access(current_user.id, current_user.username, 'delete', 'equipment', equipment_id, 'Deleted equipment')
            flash('Equipment deleted successfully.', 'success')
        
        return redirect(url_for('admin_equipment'))
    
    search_term = request.args.get('search', '').strip()
    filter_type = request.args.get('type', '')
    filter_status = request.args.get('status', '')
    filter_condition = request.args.get('condition', '')
    
    if search_term or filter_type or filter_status or filter_condition:
        equipment = search_equipment(
            search_term=search_term if search_term else None,
            equipment_type=filter_type if filter_type else None,
            status=filter_status if filter_status else None,
            condition=filter_condition if filter_condition else None
        )
    else:
        equipment = get_all_equipment()
    
    soldiers = get_all_soldiers()
    return render_template('admin/equipment.html', equipment=equipment, soldiers=soldiers,
                          search_term=search_term, filter_type=filter_type, 
                          filter_status=filter_status, filter_condition=filter_condition)

@app.route('/admin/monitoring')
@login_required
@admin_required
def admin_monitoring():
    logs = get_all_access_logs()
    users = get_all_users()
    
    user_activity = {}
    for log in logs:
        user_id = log.get('user_id')
        if user_id not in user_activity:
            user_activity[user_id] = {'count': 0, 'last_action': None}
        user_activity[user_id]['count'] += 1
        if not user_activity[user_id]['last_action']:
            user_activity[user_id]['last_action'] = log.get('timestamp')
    
    return render_template('admin/monitoring.html', logs=logs, users=users, user_activity=user_activity)

@app.route('/admin/analytics')
@login_required
@admin_required
def admin_analytics():
    def coalesce_none(d, defaults):
        result = {}
        for k, v in defaults.items():
            if isinstance(v, dict):
                raw_v = d.get(k, {}) or {}
                result[k] = {dk: (raw_v.get(dk) if raw_v.get(dk) is not None else dv) for dk, dv in v.items()}
                for rk, rv in raw_v.items():
                    if rk not in result[k]:
                        result[k][rk] = rv if rv is not None else 0
            else:
                raw_val = d.get(k)
                result[k] = raw_val if raw_val is not None else v
        return result
    
    default_resource_data = {
        'category_counts': {},
        'status_counts': {'available': 0, 'allocated': 0, 'maintenance': 0, 'depleted': 0},
        'total_resources': 0,
        'total_quantity': 0,
        'allocation_by_soldier': {},
        'total_allocations': 0
    }
    default_mission_data = {
        'total_missions': 0,
        'status_counts': {'planning': 0, 'active': 0, 'completed': 0, 'cancelled': 0},
        'priority_counts': {'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
    }
    default_equipment_data = {
        'total_equipment': 0,
        'type_counts': {},
        'status_counts': {'available': 0, 'in_use': 0, 'maintenance': 0, 'retired': 0},
        'condition_counts': {'excellent': 0, 'good': 0, 'fair': 0, 'poor': 0}
    }
    
    raw_resource = get_resource_analytics() or {}
    raw_mission = get_mission_analytics() or {}
    raw_equipment = get_equipment_analytics() or {}
    
    resource_data = coalesce_none(raw_resource, default_resource_data)
    mission_data = coalesce_none(raw_mission, default_mission_data)
    equipment_data = coalesce_none(raw_equipment, default_equipment_data)
    
    log_access(current_user.id, current_user.username, 'view', 'analytics', None, 'Viewed analytics dashboard')
    return render_template('admin/analytics.html', 
                          resource_data=resource_data,
                          mission_data=mission_data,
                          equipment_data=equipment_data)

@app.route('/soldier/dashboard')
@login_required
@soldier_required
def soldier_dashboard():
    allocations = get_allocations_for_soldier(current_user.id)
    missions = get_missions_for_soldier(current_user.id)
    equipment = get_equipment_for_soldier(current_user.id)
    messages = get_messages_for_user(current_user.id)
    unread_count = len([m for m in messages if not m.get('read')])
    
    stats = {
        'assigned_resources': len(allocations),
        'active_missions': len([m for m in missions if m.get('status') == 'active']),
        'assigned_equipment': len(equipment),
        'unread_messages': unread_count
    }
    
    return render_template('soldier/dashboard.html', stats=stats, recent_missions=missions[:5], recent_allocations=allocations[:5])

@app.route('/soldier/resources')
@login_required
@soldier_required
def soldier_resources():
    allocations = get_allocations_for_soldier(current_user.id)
    equipment = get_equipment_for_soldier(current_user.id)
    log_access(current_user.id, current_user.username, 'view', 'resources', current_user.id, 'Viewed assigned resources')
    return render_template('soldier/resources.html', allocations=allocations, equipment=equipment)

@app.route('/soldier/missions')
@login_required
@soldier_required
def soldier_missions():
    missions = get_missions_for_soldier(current_user.id)
    documents = get_documents_for_clearance(current_user.clearance_level)
    log_access(current_user.id, current_user.username, 'view', 'missions', current_user.id, 'Viewed mission details')
    return render_template('soldier/missions.html', missions=missions, documents=documents)

@app.route('/soldier/communication', methods=['GET', 'POST'])
@login_required
@soldier_required
def soldier_communication():
    if request.method == 'POST':
        recipient_id = request.form.get('recipient_id')
        subject = request.form.get('subject', '').strip()
        content = request.form.get('content', '').strip()
        
        if recipient_id and subject and content:
            encrypted_content = encrypt_message(content)
            
            attachment_id = None
            has_attachment = False
            if 'attachment' in request.files:
                file = request.files['attachment']
                if file and file.filename:
                    has_attachment = True
                    file_data = file.read()
                    encrypted_data = encrypt_file(file_data)
                    
                    filename = f"{uuid.uuid4()}_{file.filename}"
                    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    with open(filepath, 'wb') as f:
                        f.write(encrypted_data)
                    
                    doc = create_document(filename, file.filename, len(file_data), current_user.id, 
                                         current_user.clearance_level, f'Attachment for message: {subject}')
                    attachment_id = doc['id']
            
            message = create_message(current_user.id, current_user.full_name, recipient_id, 
                                    subject, encrypted_content, has_attachment, attachment_id)
            log_access(current_user.id, current_user.username, 'send', 'message', message['id'], f'Sent secure message: {subject}')
            flash('Secure message sent successfully.', 'success')
        else:
            flash('Recipient, subject, and content are required.', 'danger')
        
        return redirect(url_for('soldier_communication'))
    
    received_messages = get_messages_for_user(current_user.id)
    sent_messages = get_sent_messages(current_user.id)
    all_users = get_all_users()
    
    return render_template('soldier/communication.html', received_messages=received_messages, 
                          sent_messages=sent_messages, users=all_users)

@app.route('/admin/communication', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_communication():
    if request.method == 'POST':
        recipient_id = request.form.get('recipient_id')
        subject = request.form.get('subject', '').strip()
        content = request.form.get('content', '').strip()
        
        if recipient_id and subject and content:
            encrypted_content = encrypt_message(content)
            
            attachment_id = None
            has_attachment = False
            if 'attachment' in request.files:
                file = request.files['attachment']
                if file and file.filename:
                    has_attachment = True
                    file_data = file.read()
                    encrypted_data = encrypt_file(file_data)
                    
                    filename = f"{uuid.uuid4()}_{file.filename}"
                    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    with open(filepath, 'wb') as f:
                        f.write(encrypted_data)
                    
                    doc = create_document(filename, file.filename, len(file_data), current_user.id, 
                                         current_user.clearance_level, f'Attachment for message: {subject}')
                    attachment_id = doc['id']
            
            message = create_message(current_user.id, current_user.full_name, recipient_id, 
                                    subject, encrypted_content, has_attachment, attachment_id)
            log_access(current_user.id, current_user.username, 'send', 'message', message['id'], f'Sent secure message: {subject}')
            flash('Secure message sent successfully.', 'success')
        else:
            flash('Recipient, subject, and content are required.', 'danger')
        
        return redirect(url_for('admin_communication'))
    
    received_messages = get_messages_for_user(current_user.id)
    sent_messages = get_sent_messages(current_user.id)
    all_users = get_all_users()
    
    return render_template('admin/communication.html', received_messages=received_messages, 
                          sent_messages=sent_messages, users=all_users)

@app.route('/message/<msg_id>')
@login_required
def view_message(msg_id):
    message = get_message_by_id(msg_id)
    if not message:
        abort(404)
    
    if message['recipient_id'] != current_user.id and message['sender_id'] != current_user.id:
        abort(403)
    
    if message['recipient_id'] == current_user.id:
        mark_message_read(msg_id)
    
    try:
        decrypted_content = decrypt_message(message['encrypted_content'])
    except Exception:
        decrypted_content = '[Message could not be decrypted - encryption key may have changed]'
    
    attachment = None
    if message.get('has_attachment') and message.get('attachment_id'):
        attachment = get_document_by_id(message['attachment_id'])
    
    log_access(current_user.id, current_user.username, 'view', 'message', msg_id, 'Viewed secure message')
    
    return render_template('message_view.html', message=message, decrypted_content=decrypted_content, attachment=attachment)

@app.route('/upload', methods=['POST'])
@login_required
def upload_document():
    if 'document' not in request.files:
        flash('No file selected.', 'danger')
        return redirect(request.referrer or url_for('index'))
    
    file = request.files['document']
    if file.filename == '':
        flash('No file selected.', 'danger')
        return redirect(request.referrer or url_for('index'))
    
    description = request.form.get('description', '').strip()
    clearance_required = request.form.get('clearance_required', 'unclassified')
    
    file_data = file.read()
    encrypted_data = encrypt_file(file_data)
    
    filename = f"{uuid.uuid4()}_{file.filename}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    
    with open(filepath, 'wb') as f:
        f.write(encrypted_data)
    
    doc = create_document(filename, file.filename, len(file_data), current_user.id, clearance_required, description)
    log_access(current_user.id, current_user.username, 'upload', 'document', doc['id'], f'Uploaded encrypted document: {file.filename}')
    
    flash('Document uploaded and encrypted successfully.', 'success')
    return redirect(request.referrer or url_for('index'))

@app.route('/download/<doc_id>')
@login_required
def download_document(doc_id):
    document = get_document_by_id(doc_id)
    if not document:
        abort(404)
    
    clearance_order = ['unclassified', 'confidential', 'secret', 'top_secret']
    user_level = clearance_order.index(current_user.clearance_level) if current_user.clearance_level in clearance_order else 0
    doc_level = clearance_order.index(document['clearance_required']) if document['clearance_required'] in clearance_order else 0
    
    if user_level < doc_level:
        flash('Insufficient clearance level to access this document.', 'danger')
        log_access(current_user.id, current_user.username, 'denied', 'document', doc_id, 'Access denied - insufficient clearance')
        return redirect(request.referrer or url_for('index'))
    
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], document['filename'])
    if not os.path.exists(filepath):
        abort(404)
    
    with open(filepath, 'rb') as f:
        encrypted_data = f.read()
    
    decrypted_data = decrypt_file(encrypted_data)
    
    log_access(current_user.id, current_user.username, 'download', 'document', doc_id, f'Downloaded document: {document["original_filename"]}')
    
    return send_file(
        BytesIO(decrypted_data),
        download_name=document['original_filename'],
        as_attachment=True
    )

@app.route('/notifications')
@login_required
def notifications():
    user_notifications = get_notifications_for_user(current_user.id)
    return render_template('notifications.html', notifications=user_notifications)

@app.route('/notifications/mark-read/<notif_id>', methods=['POST'])
@login_required
def mark_notification_read_route(notif_id):
    mark_notification_read(notif_id)
    flash('Notification marked as read.', 'success')
    return redirect(url_for('notifications'))

@app.route('/notifications/mark-all-read', methods=['POST'])
@login_required
def mark_all_notifications_read_route():
    mark_all_notifications_read(current_user.id)
    flash('All notifications marked as read.', 'success')
    return redirect(url_for('notifications'))

@app.route('/documents')
@login_required
def documents():
    search_term = request.args.get('search', '').strip()
    filter_clearance = request.args.get('clearance', '')
    
    if search_term or filter_clearance:
        user_clearance = 'top_secret' if current_user.is_admin() else current_user.clearance_level
        docs = search_documents(
            search_term=search_term if search_term else None,
            clearance_level=filter_clearance if filter_clearance else None,
            user_clearance=user_clearance
        )
    else:
        if current_user.is_admin():
            docs = get_all_documents()
        else:
            docs = get_documents_for_clearance(current_user.clearance_level)
    
    for doc in docs:
        versions = get_document_versions(doc['id'])
        if versions:
            max_ver = max(v.get('version_number', 0) for v in versions)
            doc['version_count'] = len(versions)
            doc['current_version'] = doc.get('current_version', max_ver)
        else:
            doc['version_count'] = 1
            doc['current_version'] = doc.get('current_version', 1)
    
    return render_template('documents.html', documents=docs, 
                          search_term=search_term, filter_clearance=filter_clearance)

@app.route('/documents/<doc_id>/versions')
@login_required
def document_versions(doc_id):
    document = get_document_by_id(doc_id)
    if not document:
        abort(404)
    
    clearance_order = ['unclassified', 'confidential', 'secret', 'top_secret']
    user_level = clearance_order.index(current_user.clearance_level) if current_user.clearance_level in clearance_order else 0
    doc_level = clearance_order.index(document['clearance_required']) if document['clearance_required'] in clearance_order else 0
    
    if user_level < doc_level and not current_user.is_admin():
        flash('Insufficient clearance level to access this document.', 'danger')
        return redirect(url_for('documents'))
    
    versions = get_document_versions(doc_id)
    
    log_access(current_user.id, current_user.username, 'view', 'document_versions', doc_id, f'Viewed version history for: {document["original_filename"]}')
    
    return render_template('document_versions.html', document=document, versions=versions)

@app.route('/documents/<doc_id>/upload-version', methods=['POST'])
@login_required
def upload_document_version(doc_id):
    document = get_document_by_id(doc_id)
    if not document:
        flash('Document not found.', 'danger')
        return redirect(url_for('documents'))
    
    clearance_order = ['unclassified', 'confidential', 'secret', 'top_secret']
    user_level = clearance_order.index(current_user.clearance_level) if current_user.clearance_level in clearance_order else 0
    doc_level = clearance_order.index(document['clearance_required']) if document['clearance_required'] in clearance_order else 0
    
    if user_level < doc_level and not current_user.is_admin():
        flash('Insufficient clearance level to modify this document.', 'danger')
        log_access(current_user.id, current_user.username, 'denied', 'document_version', doc_id, 'Access denied - insufficient clearance for version upload')
        return redirect(url_for('documents'))
    
    if 'document' not in request.files:
        flash('No file selected.', 'danger')
        return redirect(url_for('document_versions', doc_id=doc_id))
    
    file = request.files['document']
    if file.filename == '':
        flash('No file selected.', 'danger')
        return redirect(url_for('document_versions', doc_id=doc_id))
    
    changes_description = request.form.get('changes_description', '').strip()
    
    current_doc_filename = document['filename']
    current_doc_file_size = document['file_size']
    current_doc_uploader = document.get('uploaded_by', current_user.id)
    current_doc_notes = document.get('version_notes', '')
    
    current_version_number = document.get('current_version', 1)
    new_version_number = current_version_number + 1
    
    create_document_version(
        doc_id=doc_id,
        version_number=current_version_number,
        filename=current_doc_filename,
        file_size=current_doc_file_size,
        uploaded_by=current_doc_uploader,
        changes_description=current_doc_notes if current_doc_notes else ('Initial version' if current_version_number == 1 else '')
    )
    
    file_data = file.read()
    encrypted_data = encrypt_file(file_data)
    
    version_filename = f"{uuid.uuid4()}_v{new_version_number}_{file.filename}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], version_filename)
    
    with open(filepath, 'wb') as f:
        f.write(encrypted_data)
    
    update_document(doc_id, {
        'filename': version_filename,
        'file_size': len(file_data),
        'original_filename': file.filename,
        'current_version': new_version_number,
        'version_notes': changes_description
    })
    
    log_access(current_user.id, current_user.username, 'upload', 'document_version', doc_id, 
               f'Uploaded version {new_version_number}: {file.filename}. Previous version {current_version_number} archived.')
    
    flash(f'Version {new_version_number} uploaded successfully.', 'success')
    return redirect(url_for('document_versions', doc_id=doc_id))

@app.route('/documents/version/<version_id>/download')
@login_required
def download_document_version(version_id):
    version = get_document_version_by_id(version_id)
    if not version:
        abort(404)
    
    document = get_document_by_id(version['document_id'])
    if not document:
        abort(404)
    
    clearance_order = ['unclassified', 'confidential', 'secret', 'top_secret']
    user_level = clearance_order.index(current_user.clearance_level) if current_user.clearance_level in clearance_order else 0
    doc_level = clearance_order.index(document['clearance_required']) if document['clearance_required'] in clearance_order else 0
    
    if user_level < doc_level and not current_user.is_admin():
        flash('Insufficient clearance level to access this document.', 'danger')
        log_access(current_user.id, current_user.username, 'denied', 'document_version', version_id, 'Access denied - insufficient clearance')
        return redirect(url_for('documents'))
    
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], version['filename'])
    if not os.path.exists(filepath):
        abort(404)
    
    with open(filepath, 'rb') as f:
        encrypted_data = f.read()
    
    decrypted_data = decrypt_file(encrypted_data)
    
    original_name = version['filename'].split('_', 2)[-1] if '_' in version['filename'] else version['filename']
    
    log_access(current_user.id, current_user.username, 'download', 'document_version', version_id, 
               f'Downloaded version {version["version_number"]} of document')
    
    return send_file(
        BytesIO(decrypted_data),
        download_name=f"v{version['version_number']}_{original_name}",
        as_attachment=True
    )
