import os
import uuid
from datetime import datetime
from tinydb import TinyDB, Query
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

DB_PATH = 'military_database.json'
db = TinyDB(DB_PATH)

users_table = db.table('users')
resources_table = db.table('resources')
missions_table = db.table('missions')
equipment_table = db.table('equipment')
documents_table = db.table('documents')
messages_table = db.table('messages')
access_logs_table = db.table('access_logs')
allocations_table = db.table('allocations')

class User(UserMixin):
    def __init__(self, user_data):
        self.id = user_data.get('id')
        self.username = user_data.get('username')
        self.email = user_data.get('email')
        self.password_hash = user_data.get('password_hash')
        self.role = user_data.get('role')
        self.full_name = user_data.get('full_name')
        self.rank = user_data.get('rank')
        self.unit = user_data.get('unit')
        self.service_number = user_data.get('service_number')
        self.clearance_level = user_data.get('clearance_level')
        self.created_at = user_data.get('created_at')
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_soldier(self):
        return self.role == 'soldier'

def create_user(username, email, password, role, full_name, rank, unit, service_number, clearance_level):
    User_query = Query()
    if users_table.search((User_query.username == username) | (User_query.email == email)):
        return None
    
    user_id = str(uuid.uuid4())
    user_data = {
        'id': user_id,
        'username': username,
        'email': email,
        'password_hash': generate_password_hash(password),
        'role': role,
        'full_name': full_name,
        'rank': rank,
        'unit': unit,
        'service_number': service_number,
        'clearance_level': clearance_level,
        'created_at': datetime.now().isoformat()
    }
    users_table.insert(user_data)
    return User(user_data)

def get_user_by_username(username):
    User_query = Query()
    result = users_table.search(User_query.username == username)
    if result:
        return User(result[0])
    return None

def get_user_by_id(user_id):
    User_query = Query()
    result = users_table.search(User_query.id == user_id)
    if result:
        return User(result[0])
    return None

def verify_password(user, password):
    return check_password_hash(user.password_hash, password)

def get_all_soldiers():
    User_query = Query()
    results = users_table.search(User_query.role == 'soldier')
    return [User(r) for r in results]

def get_all_users():
    results = users_table.all()
    return [User(r) for r in results]

def create_resource(name, category, quantity, status, description, created_by):
    resource_id = str(uuid.uuid4())
    resource_data = {
        'id': resource_id,
        'name': name,
        'category': category,
        'quantity': quantity,
        'status': status,
        'description': description,
        'created_by': created_by,
        'created_at': datetime.now().isoformat()
    }
    resources_table.insert(resource_data)
    return resource_data

def get_all_resources():
    return resources_table.all()

def get_resource_by_id(resource_id):
    Resource_query = Query()
    result = resources_table.search(Resource_query.id == resource_id)
    return result[0] if result else None

def update_resource(resource_id, updates):
    Resource_query = Query()
    resources_table.update(updates, Resource_query.id == resource_id)

def delete_resource(resource_id):
    Resource_query = Query()
    resources_table.remove(Resource_query.id == resource_id)

def create_mission(name, objective, status, priority, start_date, end_date, assigned_soldiers, created_by):
    mission_id = str(uuid.uuid4())
    mission_data = {
        'id': mission_id,
        'name': name,
        'objective': objective,
        'status': status,
        'priority': priority,
        'start_date': start_date,
        'end_date': end_date,
        'assigned_soldiers': assigned_soldiers,
        'created_by': created_by,
        'created_at': datetime.now().isoformat()
    }
    missions_table.insert(mission_data)
    return mission_data

def get_all_missions():
    return missions_table.all()

def get_missions_for_soldier(soldier_id):
    Mission_query = Query()
    all_missions = missions_table.all()
    soldier_missions = []
    for mission in all_missions:
        if soldier_id in mission.get('assigned_soldiers', []):
            soldier_missions.append(mission)
    return soldier_missions

def get_mission_by_id(mission_id):
    Mission_query = Query()
    result = missions_table.search(Mission_query.id == mission_id)
    return result[0] if result else None

def update_mission(mission_id, updates):
    Mission_query = Query()
    missions_table.update(updates, Mission_query.id == mission_id)

def delete_mission(mission_id):
    Mission_query = Query()
    missions_table.remove(Mission_query.id == mission_id)

def create_equipment(name, equipment_type, serial_number, status, condition, location, assigned_to):
    equipment_id = str(uuid.uuid4())
    equipment_data = {
        'id': equipment_id,
        'name': name,
        'equipment_type': equipment_type,
        'serial_number': serial_number,
        'status': status,
        'condition': condition,
        'location': location,
        'assigned_to': assigned_to,
        'created_at': datetime.now().isoformat()
    }
    equipment_table.insert(equipment_data)
    return equipment_data

def get_all_equipment():
    return equipment_table.all()

def get_equipment_for_soldier(soldier_id):
    Equipment_query = Query()
    return equipment_table.search(Equipment_query.assigned_to == soldier_id)

def get_equipment_by_id(equipment_id):
    Equipment_query = Query()
    result = equipment_table.search(Equipment_query.id == equipment_id)
    return result[0] if result else None

def update_equipment(equipment_id, updates):
    Equipment_query = Query()
    equipment_table.update(updates, Equipment_query.id == equipment_id)

def delete_equipment(equipment_id):
    Equipment_query = Query()
    equipment_table.remove(Equipment_query.id == equipment_id)

def create_document(filename, original_filename, file_size, uploaded_by, clearance_required, description):
    doc_id = str(uuid.uuid4())
    doc_data = {
        'id': doc_id,
        'filename': filename,
        'original_filename': original_filename,
        'file_size': file_size,
        'uploaded_by': uploaded_by,
        'clearance_required': clearance_required,
        'description': description,
        'encrypted': True,
        'created_at': datetime.now().isoformat()
    }
    documents_table.insert(doc_data)
    return doc_data

def get_all_documents():
    return documents_table.all()

def get_documents_for_clearance(clearance_level):
    clearance_order = ['unclassified', 'confidential', 'secret', 'top_secret']
    user_level_index = clearance_order.index(clearance_level) if clearance_level in clearance_order else 0
    all_docs = documents_table.all()
    accessible_docs = []
    for doc in all_docs:
        doc_level = doc.get('clearance_required', 'unclassified')
        doc_level_index = clearance_order.index(doc_level) if doc_level in clearance_order else 0
        if user_level_index >= doc_level_index:
            accessible_docs.append(doc)
    return accessible_docs

def get_document_by_id(doc_id):
    Doc_query = Query()
    result = documents_table.search(Doc_query.id == doc_id)
    return result[0] if result else None

def delete_document(doc_id):
    Doc_query = Query()
    documents_table.remove(Doc_query.id == doc_id)

def create_message(sender_id, sender_name, recipient_id, subject, encrypted_content, has_attachment, attachment_id):
    msg_id = str(uuid.uuid4())
    msg_data = {
        'id': msg_id,
        'sender_id': sender_id,
        'sender_name': sender_name,
        'recipient_id': recipient_id,
        'subject': subject,
        'encrypted_content': encrypted_content,
        'has_attachment': has_attachment,
        'attachment_id': attachment_id,
        'read': False,
        'created_at': datetime.now().isoformat()
    }
    messages_table.insert(msg_data)
    return msg_data

def get_messages_for_user(user_id):
    Msg_query = Query()
    return messages_table.search(Msg_query.recipient_id == user_id)

def get_sent_messages(user_id):
    Msg_query = Query()
    return messages_table.search(Msg_query.sender_id == user_id)

def get_message_by_id(msg_id):
    Msg_query = Query()
    result = messages_table.search(Msg_query.id == msg_id)
    return result[0] if result else None

def mark_message_read(msg_id):
    Msg_query = Query()
    messages_table.update({'read': True}, Msg_query.id == msg_id)

def log_access(user_id, username, action, resource_type, resource_id, details):
    log_id = str(uuid.uuid4())
    log_data = {
        'id': log_id,
        'user_id': user_id,
        'username': username,
        'action': action,
        'resource_type': resource_type,
        'resource_id': resource_id,
        'details': details,
        'timestamp': datetime.now().isoformat()
    }
    access_logs_table.insert(log_data)
    return log_data

def get_all_access_logs():
    return sorted(access_logs_table.all(), key=lambda x: x.get('timestamp', ''), reverse=True)

def get_access_logs_for_user(user_id):
    Log_query = Query()
    return sorted(access_logs_table.search(Log_query.user_id == user_id), key=lambda x: x.get('timestamp', ''), reverse=True)

def create_allocation(resource_id, resource_name, soldier_id, soldier_name, quantity, allocated_by, notes):
    alloc_id = str(uuid.uuid4())
    alloc_data = {
        'id': alloc_id,
        'resource_id': resource_id,
        'resource_name': resource_name,
        'soldier_id': soldier_id,
        'soldier_name': soldier_name,
        'quantity': quantity,
        'allocated_by': allocated_by,
        'notes': notes,
        'status': 'active',
        'created_at': datetime.now().isoformat()
    }
    allocations_table.insert(alloc_data)
    return alloc_data

def get_all_allocations():
    return allocations_table.all()

def get_allocations_for_soldier(soldier_id):
    Alloc_query = Query()
    return allocations_table.search(Alloc_query.soldier_id == soldier_id)

def update_allocation(alloc_id, updates):
    Alloc_query = Query()
    allocations_table.update(updates, Alloc_query.id == alloc_id)

def delete_allocation(alloc_id):
    Alloc_query = Query()
    allocations_table.remove(Alloc_query.id == alloc_id)

def search_resources(search_term=None, category=None, status=None):
    all_resources = resources_table.all()
    results = []
    for resource in all_resources:
        if search_term:
            term_lower = search_term.lower()
            name_match = term_lower in resource.get('name', '').lower()
            desc_match = term_lower in resource.get('description', '').lower()
            if not (name_match or desc_match):
                continue
        if category and resource.get('category') != category:
            continue
        if status and resource.get('status') != status:
            continue
        results.append(resource)
    return results

def search_documents(search_term=None, clearance_level=None, user_clearance='unclassified'):
    clearance_order = ['unclassified', 'confidential', 'secret', 'top_secret']
    user_level_index = clearance_order.index(user_clearance) if user_clearance in clearance_order else 0
    
    all_docs = documents_table.all()
    results = []
    for doc in all_docs:
        doc_level = doc.get('clearance_required', 'unclassified')
        doc_level_index = clearance_order.index(doc_level) if doc_level in clearance_order else 0
        if user_level_index < doc_level_index:
            continue
        
        if search_term:
            term_lower = search_term.lower()
            name_match = term_lower in doc.get('original_filename', '').lower()
            desc_match = term_lower in doc.get('description', '').lower()
            if not (name_match or desc_match):
                continue
        
        if clearance_level and doc.get('clearance_required') != clearance_level:
            continue
        
        results.append(doc)
    return results

def search_equipment(search_term=None, equipment_type=None, status=None, condition=None):
    all_equipment = equipment_table.all()
    results = []
    for eq in all_equipment:
        if search_term:
            term_lower = search_term.lower()
            name_match = term_lower in eq.get('name', '').lower()
            serial_match = term_lower in eq.get('serial_number', '').lower()
            location_match = term_lower in eq.get('location', '').lower()
            if not (name_match or serial_match or location_match):
                continue
        if equipment_type and eq.get('equipment_type') != equipment_type:
            continue
        if status and eq.get('status') != status:
            continue
        if condition and eq.get('condition') != condition:
            continue
        results.append(eq)
    return results

def search_missions(search_term=None, status=None, priority=None):
    all_missions = missions_table.all()
    results = []
    for mission in all_missions:
        if search_term:
            term_lower = search_term.lower()
            name_match = term_lower in mission.get('name', '').lower()
            objective_match = term_lower in mission.get('objective', '').lower()
            if not (name_match or objective_match):
                continue
        if status and mission.get('status') != status:
            continue
        if priority and mission.get('priority') != priority:
            continue
        results.append(mission)
    return results

notifications_table = db.table('notifications')

def create_notification(user_id, notification_type, title, message, related_id=None):
    notif_id = str(uuid.uuid4())
    notif_data = {
        'id': notif_id,
        'user_id': user_id,
        'type': notification_type,
        'title': title,
        'message': message,
        'related_id': related_id,
        'read': False,
        'created_at': datetime.now().isoformat()
    }
    notifications_table.insert(notif_data)
    return notif_data

def get_notifications_for_user(user_id, unread_only=False):
    Notif_query = Query()
    if unread_only:
        results = notifications_table.search((Notif_query.user_id == user_id) & (Notif_query.read == False))
    else:
        results = notifications_table.search(Notif_query.user_id == user_id)
    return sorted(results, key=lambda x: x.get('created_at', ''), reverse=True)

def mark_notification_read(notif_id):
    Notif_query = Query()
    notifications_table.update({'read': True}, Notif_query.id == notif_id)

def mark_all_notifications_read(user_id):
    Notif_query = Query()
    notifications_table.update({'read': True}, Notif_query.user_id == user_id)

def get_unread_notification_count(user_id):
    Notif_query = Query()
    return len(notifications_table.search((Notif_query.user_id == user_id) & (Notif_query.read == False)))

document_versions_table = db.table('document_versions')

def create_document_version(doc_id, version_number, filename, file_size, uploaded_by, changes_description):
    version_id = str(uuid.uuid4())
    version_data = {
        'id': version_id,
        'document_id': doc_id,
        'version_number': version_number,
        'filename': filename,
        'file_size': file_size,
        'uploaded_by': uploaded_by,
        'changes_description': changes_description,
        'created_at': datetime.now().isoformat()
    }
    document_versions_table.insert(version_data)
    return version_data

def get_document_versions(doc_id):
    Version_query = Query()
    results = document_versions_table.search(Version_query.document_id == doc_id)
    return sorted(results, key=lambda x: x.get('version_number', 0), reverse=True)

def get_document_version_by_id(version_id):
    Version_query = Query()
    result = document_versions_table.search(Version_query.id == version_id)
    return result[0] if result else None

def update_document(doc_id, updates):
    Doc_query = Query()
    documents_table.update(updates, Doc_query.id == doc_id)

def get_resource_analytics():
    resources = resources_table.all()
    allocations = allocations_table.all()
    
    category_counts = {}
    status_counts = {'available': 0, 'allocated': 0, 'maintenance': 0, 'depleted': 0}
    total_quantity = 0
    
    for resource in resources:
        category = resource.get('category', 'Other')
        category_counts[category] = category_counts.get(category, 0) + 1
        status = resource.get('status', 'available')
        if status in status_counts:
            status_counts[status] += 1
        total_quantity += resource.get('quantity', 0)
    
    allocation_by_soldier = {}
    for alloc in allocations:
        soldier_name = alloc.get('soldier_name', 'Unknown')
        allocation_by_soldier[soldier_name] = allocation_by_soldier.get(soldier_name, 0) + alloc.get('quantity', 0)
    
    return {
        'category_counts': category_counts,
        'status_counts': status_counts,
        'total_resources': len(resources),
        'total_quantity': total_quantity,
        'allocation_by_soldier': allocation_by_soldier,
        'total_allocations': len(allocations)
    }

def get_mission_analytics():
    missions = missions_table.all()
    
    status_counts = {'planning': 0, 'active': 0, 'completed': 0, 'cancelled': 0}
    priority_counts = {'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
    
    for mission in missions:
        status = mission.get('status', 'planning')
        if status in status_counts:
            status_counts[status] += 1
        priority = mission.get('priority', 'medium')
        if priority in priority_counts:
            priority_counts[priority] += 1
    
    return {
        'total_missions': len(missions),
        'status_counts': status_counts,
        'priority_counts': priority_counts
    }

def get_equipment_analytics():
    equipment = equipment_table.all()
    
    type_counts = {}
    status_counts = {'available': 0, 'in_use': 0, 'maintenance': 0, 'retired': 0}
    condition_counts = {'excellent': 0, 'good': 0, 'fair': 0, 'poor': 0}
    
    for eq in equipment:
        eq_type = eq.get('equipment_type', 'Other')
        type_counts[eq_type] = type_counts.get(eq_type, 0) + 1
        status = eq.get('status', 'available')
        if status in status_counts:
            status_counts[status] += 1
        condition = eq.get('condition', 'good')
        if condition in condition_counts:
            condition_counts[condition] += 1
    
    return {
        'total_equipment': len(equipment),
        'type_counts': type_counts,
        'status_counts': status_counts,
        'condition_counts': condition_counts
    }
