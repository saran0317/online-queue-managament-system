import os
from flask import Flask, jsonify, request, render_template_string
from datetime import datetime

app = Flask(__name__)

# --- QUEUE BACKEND CORE ---
class Customer:
    def __init__(self, ticket_number, name, service_type, is_vip=False):
        self.ticket_number = ticket_number
        self.name = name
        self.service_type = service_type
        self.is_vip = is_vip
        self.arrival_time = datetime.now()
        self.status = 'Waiting'

class QueueManager:
    def __init__(self, avg_service_time_mins=5):
        self.waiting_queue = []
        self.served_customers = []
        self.ticket_counter = 100
        self.avg_service_time = avg_service_time_mins
        self.current_serving = None

    def issue_ticket(self, name, service_type, is_vip=False):
        self.ticket_counter += 1
        ticket_id = f'VIP-{self.ticket_counter}' if is_vip else f'REG-{self.ticket_counter}'
        new_customer = Customer(ticket_id, name, service_type, is_vip)
        if is_vip:
            insert_idx = 0
            while insert_idx < len(self.waiting_queue) and self.waiting_queue[insert_idx].is_vip:
                insert_idx += 1
            self.waiting_queue.insert(insert_idx, new_customer)
        else:
            self.waiting_queue.append(new_customer)
        return new_customer

    def serve_next(self):
        if not self.waiting_queue:
            self.current_serving = None
            return None
        self.current_serving = self.waiting_queue.pop(0)
        self.current_serving.status = 'Serving'
        self.served_customers.append(self.current_serving)
        return self.current_serving

    def clear_queue(self):
        self.waiting_queue.clear()
        self.served_customers.clear()
        self.current_serving = None
        self.ticket_counter = 100

system = QueueManager()

# --- HTML/JS FRONTEND ---
HTML_TEMPLATE = ""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Online Queue Management System</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-100 min-h-screen font-sans">
    <nav class="bg-indigo-600 text-white p-4 shadow-md">
        <div class="container mx-auto flex justify-between items-center">
            <h1 class="text-2xl font-bold">🎫 QueueFlow</h1>
            <span class="bg-indigo-700 px-3 py-1 rounded text-sm font-semibold">Active Admin Panel</span>
        </div>
    </nav>

    <div class="container mx-auto p-6 grid grid-cols-1 md:grid-cols-3 gap-6">
        <!-- Left Panel: Issue Ticket -->
        <div class="bg-white p-6 rounded-lg shadow-sm border border-slate-200">
            <h2 class="text-xl font-bold mb-4 text-slate-800">Issue New Ticket</h2>
            <div class="space-y-4">
                <div>
                    <label class="block text-sm font-medium text-slate-600">Customer Name</label>
                    <input id="custName" type="text" class="w-full mt-1 p-2 border border-slate-300 rounded focus:outline-none focus:ring-2 focus:ring-indigo-500">
                </div>
                <div>
                    <label class="block text-sm font-medium text-slate-600">Service Department</label>
                    <select id="dept" class="w-full mt-1 p-2 border border-slate-300 rounded focus:outline-none focus:ring-2 focus:ring-indigo-500">
                        <option>Account Queries</option>
                        <option>Technical Support</option>
                        <option>Cashier</option>
                        <option>General Enquiry</option>
                    </select>
                </div>
                <div class="flex items-center">
                    <input id="isVip" type="checkbox" class="h-4 w-4 text-indigo-600 focus:ring-indigo-500 border-slate-300 rounded">
                    <label for="isVip" class="ml-2 text-sm text-slate-700 font-semibold">VIP Fast-Track Priority</label>
                </div>
                <button onclick="issueTicket()" class="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-semibold py-2 px-4 rounded transition-colors">
                    Generate Ticket
                </button>
            </div>
        </div>

        <!-- Middle Panel: Live Service Counter -->
        <div class="bg-white p-6 rounded-lg shadow-sm border border-slate-200 flex flex-col justify-between">
            <div>
                <h2 class="text-xl font-bold mb-4 text-slate-800">Now Serving</h2>
                <div id="servingBox" class="bg-indigo-50 border border-indigo-100 rounded-lg p-6 text-center">
                    <!-- Dynamic content -->
                </div>
            </div>
            <div class="mt-6 space-y-2">
                <button onclick="serveNext()" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-semibold py-2 px-4 rounded transition-colors">
                    Serve Next Customer
                </button>
                <button onclick="resetQueue()" class="w-full bg-red-100 hover:bg-red-200 text-red-700 font-semibold py-2 px-4 rounded transition-colors">
                    Reset Dashboard
                </button>
            </div>
        </div>

        <!-- Right Panel: Live Queue Status -->
        <div class="bg-white p-6 rounded-lg shadow-sm border border-slate-200">
            <h2 class="text-xl font-bold mb-4 text-slate-800">Waiting Line (<span id="waitingCount">0</span>)</h2>
            <div class="overflow-y-auto max-h-[350px] space-y-2" id="queueLine">
                <!-- Dynamic items -->
            </div>
        </div>
    </div>

    <script>
        async function fetchState() {
            const res = await fetch('/api/state');
            const data = await res.json();
            
            // Update Serving Dashboard
            const servingBox = document.getElementById('servingBox');
            if (data.current_serving) {
                servingBox.innerHTML = `
                    <span class="text-xs font-semibold uppercase tracking-wider text-indigo-600">Ticket ID</span>
                    <h1 class="text-4xl font-extrabold text-indigo-900 my-1">${data.current_serving.ticket_number}</h1>
                    <p class="text-lg font-medium text-slate-700">${data.current_serving.name}</p>
                    <span class="inline-block mt-2 px-3 py-1 bg-indigo-200 text-indigo-800 text-xs font-bold rounded-full">${data.current_serving.service_type}</span>
                `;
            } else {
                servingBox.innerHTML = `<p class="text-slate-500 py-6">No active ticket is being served.</p>`;
            }

            // Update Waiting Counter
            document.getElementById('waitingCount').innerText = data.waiting_queue.length;

            // Update Queue List
            const queueLine = document.getElementById('queueLine');
            queueLine.innerHTML = '';
            if (data.waiting_queue.length === 0) {
                queueLine.innerHTML = '<p class="text-slate-400 text-center py-8 text-sm">Queue is empty</p>';
            } else {
                data.waiting_queue.forEach((cust, index) => {
                    const isVip = cust.is_vip;
                    queueLine.innerHTML += `
                        <div class="flex justify-between items-center p-3 ${isVip ? 'bg-amber-50 border-amber-200' : 'bg-slate-50 border-slate-200'} border rounded-lg">
                            <div>
                                <span class="font-bold ${isVip ? 'text-amber-700' : 'text-indigo-600'}">${cust.ticket_number}</span>
                                <span class="text-slate-800 ml-2 font-medium">${cust.name}</span>
                                <div class="text-xs text-slate-500">${cust.service_type}</div>
                            </div>
                            <div class="text-right">
                                <span class="text-xs font-semibold bg-slate-200 text-slate-700 px-2 py-1 rounded-full">${index * 5} mins</span>
                            </div>
                        </div>
                    `;
                });
            }
        }

        async function issueTicket() {
            const name = document.getElementById('custName').value.trim();
            const dept = document.getElementById('dept').value;
            const isVip = document.getElementById('isVip').checked;
            if (!name) return alert('Please enter a customer name!');
            
            await fetch('/api/issue', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ name, service_type: dept, is_vip: isVip })
            });
            document.getElementById('custName').value = '';
            document.getElementById('isVip').checked = false;
            fetchState();
        }

        async function serveNext() {
            await fetch('/api/serve', { method: 'POST' });
            fetchState();
        }

        async function resetQueue() {
            await fetch('/api/reset', { method: 'POST' });
            fetchState();
        }

        // Initial fetch and polling
        fetchState();
        setInterval(fetchState, 3000);
    </script>
</body>
</html>
""

# --- BACKEND API ROUTES ---
@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/state', methods=['GET'])
def get_state():
    return jsonify({
        'current_serving': system.current_serving.__dict__ if system.current_serving else None,
        'waiting_queue': [c.__dict__ for c in system.waiting_queue]
    })

@app.route('/api/issue', methods=['POST'])
def api_issue():
    data = request.json
    cust = system.issue_ticket(data['name'], data['service_type'], data['is_vip'])
    return jsonify(cust.__dict__)

@app.route('/api/serve', methods=['POST'])
def api_serve():
    cust = system.serve_next()
    return jsonify(cust.__dict__ if cust else {})

@app.route('/api/reset', methods=['POST'])
def api_reset():
    system.clear_queue()
    return jsonify({'status': 'reset'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
