document.addEventListener('DOMContentLoaded', () => {
    // State
    let tasks = [];
    let currentStrategy = 'smart';

    // Elements
    const taskForm = document.getElementById('task-form');
    const jsonInput = document.getElementById('json-input');
    const loadJsonBtn = document.getElementById('load-json-btn');
    const analyzeBtn = document.getElementById('analyze-btn');
    const taskList = document.getElementById('task-list');
    const resultsContainer = document.getElementById('results-container');
    const loadingState = document.getElementById('loading-state');
    const tabBtns = document.querySelectorAll('.tab-btn');
    const strategyInputs = document.querySelectorAll('input[name="strategy"]');

    // Tab Switching
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            
            btn.classList.add('active');
            document.getElementById(`${btn.dataset.tab}-tab`).classList.add('active');
        });
    });

    // Strategy Switching
    strategyInputs.forEach(input => {
        input.addEventListener('change', (e) => {
            currentStrategy = e.target.value;
            renderTasks();
        });
    });

    // Add Task Manually
    taskForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const newTask = {
            id: Date.now(), // Temporary ID
            title: document.getElementById('title').value,
            due_date: document.getElementById('due_date').value,
            estimated_hours: parseFloat(document.getElementById('estimated_hours').value),
            importance: parseInt(document.getElementById('importance').value),
            dependencies: document.getElementById('dependencies').value
                .split(',')
                .map(s => parseInt(s.trim()))
                .filter(n => !isNaN(n))
        };
        
        tasks.push(newTask);
        alert('Task added to list! Click "Analyze" to see results.');
        taskForm.reset();
    });

    // Load JSON
    loadJsonBtn.addEventListener('click', () => {
        try {
            const data = JSON.parse(jsonInput.value);
            if (Array.isArray(data)) {
                tasks = [...tasks, ...data];
                alert(`${data.length} tasks loaded! Click "Analyze" to see results.`);
                jsonInput.value = '';
            } else {
                alert('Invalid JSON: Must be an array of objects.');
            }
        } catch (err) {
            alert('Invalid JSON format.');
        }
    });

    // Analyze Tasks
    analyzeBtn.addEventListener('click', async () => {
        if (tasks.length === 0) {
            alert('Please add some tasks first.');
            return;
        }

        showLoading(true);
        
        try {
            const response = await fetch('/api/tasks/analyze/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken')
                },
                body: JSON.stringify(tasks)
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || 'Analysis failed');
            }

            tasks = await response.json();
            renderTasks();
            resultsContainer.classList.remove('hidden');
        } catch (err) {
            alert(err.message);
        } finally {
            showLoading(false);
        }
    });

    // Render Tasks
    function renderTasks() {
        taskList.innerHTML = '';
        
        // Sort based on strategy
        let sortedTasks = [...tasks];
        
        switch (currentStrategy) {
            case 'smart':
                sortedTasks.sort((a, b) => b.priority_score - a.priority_score);
                break;
            case 'fastest':
                sortedTasks.sort((a, b) => a.estimated_hours - b.estimated_hours);
                break;
            case 'impact':
                sortedTasks.sort((a, b) => b.importance - a.importance);
                break;
            case 'deadline':
                sortedTasks.sort((a, b) => new Date(a.due_date) - new Date(b.due_date));
                break;
        }

        sortedTasks.forEach(task => {
            const card = document.createElement('div');
            card.className = 'task-card';
            
            // Determine color based on score (only relevant for smart sort usually, but good to have)
            let color = '#10b981'; // Green
            if (task.priority_score >= 8) color = '#ef4444'; // Red
            else if (task.priority_score >= 5) color = '#f59e0b'; // Orange
            
            card.style.setProperty('--indicator-color', color);

            card.innerHTML = `
                <div class="task-info">
                    <h3>${task.title}</h3>
                    <div class="task-meta">
                        <span>📅 ${task.due_date}</span>
                        <span>⏱️ ${task.estimated_hours}h</span>
                        <span>⭐ ${task.importance}/10</span>
                    </div>
                </div>
                <div class="task-score">
                    <div class="score-badge">${task.priority_score}</div>
                    <span class="score-label">Priority Score</span>
                </div>
            `;
            taskList.appendChild(card);
        });
    }

    function showLoading(isLoading) {
        if (isLoading) {
            loadingState.classList.remove('hidden');
            resultsContainer.classList.add('hidden');
        } else {
            loadingState.classList.add('hidden');
        }
    }

    // Helper to get CSRF token
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
});
