from datetime import date

def calculate_priority_score(task_data, all_tasks_map=None):
    """
    Calculates the priority score for a task.
    task_data: dict or Task object.
    all_tasks_map: dict of {task_id: task_data} for dependency resolution (optional).
    """
    
    # 1. Urgency (40%)
    if isinstance(task_data, dict):
        due_date = task_data.get('due_date')
        importance_score = task_data.get('importance', 1)
        estimated_hours = task_data.get('estimated_hours', 1)
    else:
        due_date = task_data.due_date
        importance_score = task_data.importance
        estimated_hours = task_data.estimated_hours

    if isinstance(due_date, str):
        due_date = date.fromisoformat(due_date)
    
    if due_date:
        days_until_due = (due_date - date.today()).days
        if days_until_due <= 0:
            urgency_score = 10
        elif days_until_due <= 9:
            urgency_score = 10 - days_until_due
        else:
            urgency_score = 1
    else:
        urgency_score = 1
    # Map 1 hour -> 10, 10+ hours -> 1
    effort_score = max(1, min(10, 11 - estimated_hours))
    
    # 4. Dependencies (10%) - Tasks that block others get higher score
    # We need to know how many tasks depend on THIS task.
    # If task_data is a model instance, we can use reverse relation.
    # If it's a dict (from API input), we might not have this info easily unless provided.
    # For the stateless API, we might assume 0 or calculate from the provided list.
    
    dependency_count = 0
    if hasattr(task_data, 'task_set'): # Model instance
        dependency_count = task_data.task_set.count()
    elif all_tasks_map: # Stateless calculation
        # Count how many tasks in all_tasks_map have this task's ID in their dependencies
        task_id = task_data.get('id')
        if task_id:
            for other_task in all_tasks_map.values():
                if task_id in other_task.get('dependencies', []):
                    dependency_count += 1
    
    dependency_score = min(10, 1 + dependency_count * 2) # Boost score for dependencies

    # Weighted Sum
    total_score = (urgency_score * 0.4) + (importance_score * 0.3) + (effort_score * 0.2) + (dependency_score * 0.1)
    
    return round(total_score, 2)

def detect_circular_dependencies(tasks):
    """
    Detects circular dependencies in a list of tasks.
    tasks: list of dicts with 'id' and 'dependencies' (list of IDs).
    Returns a list of task IDs involved in cycles.
    """
    adj_list = {t['id']: t.get('dependencies', []) for t in tasks}
    visited = set()
    recursion_stack = set()
    cycles = set()

    def dfs(node):
        visited.add(node)
        recursion_stack.add(node)
        
        for neighbor in adj_list.get(node, []):
            if neighbor not in visited:
                if dfs(neighbor):
                    return True
            elif neighbor in recursion_stack:
                cycles.add(node)
                return True
        
        recursion_stack.remove(node)
        return False

    for task_id in adj_list:
        if task_id not in visited:
            dfs(task_id)
            
    return list(cycles)
