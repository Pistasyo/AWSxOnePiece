/* ==============================================
   Grand Line Cloud - Interactive JavaScript
   ============================================== */

// --- Utility ---
function showToast(msg, isError = false) {
    const t = document.getElementById('toast');
    if (!t) return;
    t.textContent = msg;
    t.className = 'toast show' + (isError ? ' error' : '');
    setTimeout(() => t.className = 'toast', 3000);
}

async function api(url, options = {}) {
    try {
        const res = await fetch(url, {
            headers: { 'Content-Type': 'application/json' },
            ...options,
        });
        const data = await res.json();
        if (!res.ok) {
            showToast(data.error || 'Something went wrong!', true);
            return null;
        }
        return data;
    } catch (e) {
        showToast('Network error!', true);
        return null;
    }
}

// --- Tab System ---
document.querySelectorAll('.pg-tab').forEach(tab => {
    tab.addEventListener('click', () => {
        document.querySelectorAll('.pg-tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.pg-panel').forEach(p => p.classList.remove('active'));
        tab.classList.add('active');
        document.getElementById('panel-' + tab.dataset.tab).classList.add('active');
    });
});

// --- Dashboard Metrics ---
async function refreshMetrics() {
    const data = await api('/api/cloudwatch/metrics');
    if (!data) return;
    const m = data.metrics;
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set('metricVaults', m.treasure_vaults);
    set('metricCrew', m.active_crew);
    set('metricTables', m.poneglyph_tables);
    set('metricQueues', m.den_den_mushi_queues);
    set('metricEvents', m.total_events);
}

// ============================
// S3 - Treasure Vault
// ============================
async function s3CreateBucket() {
    const name = document.getElementById('s3BucketName').value.trim();
    if (!name) return showToast('Enter a vault name!', true);
    const data = await api('/api/s3/create-bucket', {
        method: 'POST',
        body: JSON.stringify({ bucket_name: name }),
    });
    if (data) {
        showToast(data.message);
        document.getElementById('s3BucketName').value = '';
        s3Refresh();
    }
}

async function s3PutObject() {
    const bucket = document.getElementById('s3BucketSelect').value;
    const key = document.getElementById('s3ObjectKey').value.trim();
    const content = document.getElementById('s3ObjectContent').value.trim();
    if (!bucket) return showToast('Select a vault first!', true);
    if (!key) return showToast('Enter a treasure key!', true);
    const data = await api('/api/s3/put-object', {
        method: 'POST',
        body: JSON.stringify({ bucket_name: bucket, key, content }),
    });
    if (data) {
        showToast(data.message);
        document.getElementById('s3ObjectKey').value = '';
        document.getElementById('s3ObjectContent').value = '';
        s3Refresh();
    }
}

async function s3DeleteObject(bucket, key) {
    const data = await api('/api/s3/delete-object', {
        method: 'DELETE',
        body: JSON.stringify({ bucket_name: bucket, key }),
    });
    if (data) {
        showToast(data.message);
        s3Refresh();
    }
}

async function s3Refresh() {
    const bucketsData = await api('/api/s3/list-buckets');
    if (!bucketsData) return;
    // Update select
    const sel = document.getElementById('s3BucketSelect');
    const curVal = sel.value;
    sel.innerHTML = '<option value="">-- Select Vault --</option>';
    bucketsData.vaults.forEach(b => {
        sel.innerHTML += `<option value="${b.name}">${b.name} (${b.object_count} items)</option>`;
    });
    if (curVal) sel.value = curVal;

    // Show results
    const results = document.getElementById('s3Results');
    if (bucketsData.vaults.length === 0) {
        results.innerHTML = '<p class="empty-state">No treasure vaults yet. Create one above!</p>';
        refreshMetrics();
        return;
    }

    let html = '';
    for (const bucket of bucketsData.vaults) {
        html += `<div class="result-item" style="border-left: 3px solid #f39c12">
            <div class="result-item-info">
                <div class="result-item-title"><i class="fas fa-gem" style="color:#f39c12"></i> ${bucket.name}</div>
                <div class="result-item-sub">${bucket.object_count} treasures | Created: ${new Date(bucket.created).toLocaleString()}</div>
            </div>
        </div>`;
        // Load objects for this bucket
        const objData = await api(`/api/s3/list-objects?bucket_name=${encodeURIComponent(bucket.name)}`);
        if (objData && objData.objects.length > 0) {
            objData.objects.forEach(obj => {
                html += `<div class="result-item" style="margin-left: 1.5rem; border-left: 3px solid #f39c1266">
                    <div class="result-item-info">
                        <div class="result-item-title">${obj.key}</div>
                        <div class="result-item-sub">${obj.size} bytes | Modified: ${new Date(obj.last_modified).toLocaleString()}</div>
                    </div>
                    <div class="result-item-actions">
                        <button class="btn btn-sm btn-danger" onclick="s3DeleteObject('${bucket.name}', '${obj.key}')"><i class="fas fa-trash"></i></button>
                    </div>
                </div>`;
            });
        }
    }
    results.innerHTML = html;
    refreshMetrics();
}

// ============================
// EC2 - Crew Members
// ============================
async function ec2Launch() {
    const name = document.getElementById('ec2Name').value.trim() || `crew-${Date.now().toString(36)}`;
    const type = document.getElementById('ec2Type').value;
    const data = await api('/api/ec2/launch', {
        method: 'POST',
        body: JSON.stringify({ name, instance_type: type }),
    });
    if (data) {
        showToast(data.message);
        document.getElementById('ec2Name').value = '';
        ec2Refresh();
    }
}

async function ec2Action(instanceId, action) {
    const data = await api('/api/ec2/action', {
        method: 'POST',
        body: JSON.stringify({ instance_id: instanceId, action }),
    });
    if (data) {
        showToast(data.message);
        ec2Refresh();
    }
}

async function ec2Refresh() {
    const data = await api('/api/ec2/list');
    if (!data) return;
    const results = document.getElementById('ec2Results');
    if (data.instances.length === 0) {
        results.innerHTML = '<p class="empty-state">No crew members yet. Recruit someone above!</p>';
        refreshMetrics();
        return;
    }
    let html = '';
    data.instances.forEach(inst => {
        const isRunning = inst.state === 'running';
        html += `<div class="result-item" style="border-left: 3px solid ${isRunning ? '#2ecc71' : '#e74c3c'}">
            <div class="result-item-info">
                <div class="result-item-title">
                    <i class="fas fa-anchor" style="color:${isRunning ? '#2ecc71' : '#e74c3c'}"></i>
                    ${inst.name}
                    <span class="result-item-badge ${isRunning ? 'badge-running' : 'badge-stopped'}">${inst.state}</span>
                    <span class="result-item-badge badge-power">⚡ ${inst.power}</span>
                </div>
                <div class="result-item-sub">
                    ${inst.id} | ${inst.type} (${inst.type_name}) | Like: ${inst.op_character}
                </div>
            </div>
            <div class="result-item-actions">
                ${isRunning ?
                    `<button class="btn btn-sm btn-secondary" onclick="ec2Action('${inst.id}','stop')"><i class="fas fa-pause"></i> Stop</button>` :
                    `<button class="btn btn-sm btn-success" onclick="ec2Action('${inst.id}','start')"><i class="fas fa-play"></i> Start</button>`
                }
                <button class="btn btn-sm btn-danger" onclick="ec2Action('${inst.id}','terminate')"><i class="fas fa-skull"></i> Terminate</button>
            </div>
        </div>`;
    });
    results.innerHTML = html;
    refreshMetrics();
}

// ============================
// Lambda - Devil Fruits
// ============================
let selectedFruit = null;

async function loadFruits() {
    const data = await api('/api/lambda/list-fruits');
    if (!data) return;
    const grid = document.getElementById('fruitGrid');
    if (!grid) return;
    let html = '';
    Object.entries(data.devil_fruits).forEach(([id, fruit]) => {
        html += `<div class="fruit-card" data-fruit="${id}" onclick="selectFruit('${id}', this)">
            <div class="fruit-name">${fruit.name}</div>
            <div class="fruit-type">${fruit.type}</div>
            <div class="fruit-power">${fruit.power}</div>
        </div>`;
    });
    grid.innerHTML = html;
}

function selectFruit(id, el) {
    document.querySelectorAll('.fruit-card').forEach(c => c.classList.remove('selected'));
    el.classList.add('selected');
    selectedFruit = id;
}

async function lambdaInvoke() {
    if (!selectedFruit) return showToast('Select a Devil Fruit first!', true);
    const payload = document.getElementById('lambdaPayload').value;
    if (!payload) return showToast('Enter some input!', true);
    const data = await api('/api/lambda/invoke', {
        method: 'POST',
        body: JSON.stringify({ fruit_id: selectedFruit, payload }),
    });
    if (!data) return;
    document.getElementById('lambdaResults').innerHTML = `
        <div class="lambda-result">
            <h4><i class="fas fa-bolt"></i> ${data.fruit} (${data.type})</h4>
            <div class="lambda-io">
                <div><label>Input</label><div>${data.input}</div></div>
                <div><label>Output</label><div class="output-text">${data.output}</div></div>
            </div>
            <div class="lambda-duration">
                Duration: ${data.duration_ms}ms | Billed: ${data.billed_duration_ms}ms (min 100ms, like real Lambda!)
            </div>
        </div>
    `;
    refreshMetrics();
}

// ============================
// DynamoDB - Poneglyphs
// ============================
async function ddbCreateTable() {
    const name = document.getElementById('ddbTableName').value.trim();
    const pk = document.getElementById('ddbPartitionKey').value.trim() || 'id';
    if (!name) return showToast('Enter a collection name!', true);
    const data = await api('/api/dynamodb/create-table', {
        method: 'POST',
        body: JSON.stringify({ table_name: name, partition_key: pk }),
    });
    if (data) {
        showToast(data.message);
        document.getElementById('ddbTableName').value = '';
        ddbRefresh();
    }
}

async function ddbPutItem() {
    const table = document.getElementById('ddbTableSelect').value;
    const key = document.getElementById('ddbKey').value.trim();
    const dataStr = document.getElementById('ddbData').value.trim();
    if (!table) return showToast('Select a collection first!', true);
    if (!key) return showToast('Enter a key value!', true);

    let item;
    try {
        item = dataStr ? JSON.parse(dataStr) : {};
    } catch {
        item = { data: dataStr };
    }

    // Get the partition key for this table
    const tablesData = await api('/api/dynamodb/list-tables');
    const tableInfo = tablesData.tables.find(t => t.name === table);
    if (tableInfo) {
        item[tableInfo.partition_key] = key;
    }

    const data = await api('/api/dynamodb/put-item', {
        method: 'POST',
        body: JSON.stringify({ table_name: table, item }),
    });
    if (data) {
        showToast(data.message);
        document.getElementById('ddbKey').value = '';
        document.getElementById('ddbData').value = '';
        ddbRefresh();
    }
}

async function ddbRefresh() {
    const tablesData = await api('/api/dynamodb/list-tables');
    if (!tablesData) return;

    const sel = document.getElementById('ddbTableSelect');
    const curVal = sel.value;
    sel.innerHTML = '<option value="">-- Select Collection --</option>';
    tablesData.tables.forEach(t => {
        sel.innerHTML += `<option value="${t.name}">${t.name} (${t.item_count} items, key: ${t.partition_key})</option>`;
    });
    if (curVal) sel.value = curVal;

    const results = document.getElementById('ddbResults');
    if (tablesData.tables.length === 0) {
        results.innerHTML = '<p class="empty-state">No Poneglyph collections yet. Carve one above!</p>';
        refreshMetrics();
        return;
    }

    let html = '';
    for (const table of tablesData.tables) {
        html += `<div class="result-item" style="border-left: 3px solid #1abc9c">
            <div class="result-item-info">
                <div class="result-item-title"><i class="fas fa-database" style="color:#1abc9c"></i> ${table.name}</div>
                <div class="result-item-sub">Key: ${table.partition_key} | ${table.item_count} inscriptions</div>
            </div>
        </div>`;
        const scanData = await api(`/api/dynamodb/scan?table_name=${encodeURIComponent(table.name)}`);
        if (scanData && scanData.items.length > 0) {
            scanData.items.forEach(item => {
                html += `<div class="result-item" style="margin-left: 1.5rem; border-left: 3px solid #1abc9c66">
                    <div class="result-item-info">
                        <div class="result-item-title">${JSON.stringify(item)}</div>
                    </div>
                </div>`;
            });
        }
    }
    results.innerHTML = html;
    refreshMetrics();
}

// ============================
// SQS - Den Den Mushi
// ============================
async function sqsCreateQueue() {
    const name = document.getElementById('sqsQueueName').value.trim();
    if (!name) return showToast('Enter a queue name!', true);
    const data = await api('/api/sqs/create-queue', {
        method: 'POST',
        body: JSON.stringify({ queue_name: name }),
    });
    if (data) {
        showToast(data.message);
        document.getElementById('sqsQueueName').value = '';
        sqsRefresh();
    }
}

async function sqsSend() {
    const queue = document.getElementById('sqsQueueSelect').value;
    const msg = document.getElementById('sqsMessage').value.trim();
    if (!queue) return showToast('Select a queue first!', true);
    if (!msg) return showToast('Enter a message!', true);
    const data = await api('/api/sqs/send-message', {
        method: 'POST',
        body: JSON.stringify({ queue_name: queue, message_body: msg }),
    });
    if (data) {
        showToast(data.message);
        document.getElementById('sqsMessage').value = '';
        sqsRefresh();
    }
}

async function sqsReceive() {
    const queue = document.getElementById('sqsQueueSelect').value;
    if (!queue) return showToast('Select a queue first!', true);
    const data = await api('/api/sqs/receive-message', {
        method: 'POST',
        body: JSON.stringify({ queue_name: queue }),
    });
    if (data) {
        if (data.received) {
            showToast(`Received: "${data.received.body}"`);
        } else {
            showToast(data.message);
        }
        sqsRefresh();
    }
}

async function sqsRefresh() {
    const queuesData = await api('/api/sqs/list-queues');
    if (!queuesData) return;

    const sel = document.getElementById('sqsQueueSelect');
    const curVal = sel.value;
    sel.innerHTML = '<option value="">-- Select Queue --</option>';
    queuesData.queues.forEach(q => {
        sel.innerHTML += `<option value="${q.name}">${q.name} (${q.message_count} msgs)</option>`;
    });
    if (curVal) sel.value = curVal;

    const results = document.getElementById('sqsResults');
    if (queuesData.queues.length === 0) {
        results.innerHTML = '<p class="empty-state">No Den Den Mushi queues yet. Create one above!</p>';
        refreshMetrics();
        return;
    }

    let html = '';
    queuesData.queues.forEach(q => {
        html += `<div class="result-item" style="border-left: 3px solid #e91e63">
            <div class="result-item-info">
                <div class="result-item-title"><i class="fas fa-comment-dots" style="color:#e91e63"></i> ${q.name} 🐌</div>
                <div class="result-item-sub">${q.message_count} pending messages | Created: ${new Date(q.created).toLocaleString()}</div>
            </div>
        </div>`;
    });
    results.innerHTML = html;
    refreshMetrics();
}

// ============================
// IAM - Crew Roles
// ============================
async function loadIAM() {
    const data = await api('/api/iam/list-roles');
    if (!data) return;
    const results = document.getElementById('iamResults');
    if (!results) return;
    let html = '';
    Object.values(data.roles).forEach(role => {
        html += `<div class="iam-card">
            <div class="iam-role-name">${role.name}</div>
            <div class="iam-op-char">${role.one_piece}</div>
            <div class="iam-desc">${role.description}</div>
            <div class="iam-perms">
                ${role.permissions.map(p => `<span class="iam-perm-tag">${p}</span>`).join('')}
            </div>
        </div>`;
    });
    results.innerHTML = html;
}

// ============================
// CloudWatch - Observation Haki
// ============================
async function loadLogs() {
    const filter = document.getElementById('cwFilter')?.value || '';
    const data = await api(`/api/cloudwatch/logs?limit=50&service=${encodeURIComponent(filter)}`);
    if (!data) return;
    const results = document.getElementById('cwResults');
    if (data.logs.length === 0) {
        results.innerHTML = '<p class="empty-state">No events yet. Use other services to generate logs!</p>';
        return;
    }
    let html = '';
    data.logs.forEach(log => {
        html += `<div class="log-entry">
            <span class="log-time">${new Date(log.timestamp).toLocaleTimeString()}</span>
            <span class="log-service">${log.service}</span>
            <span class="log-action">${log.action}</span>
            <span class="log-details">${log.details}</span>
        </div>`;
    });
    results.innerHTML = html;
}

// ============================
// Init on page load
// ============================
document.addEventListener('DOMContentLoaded', () => {
    // Only run on playground page
    if (document.querySelector('.playground-container')) {
        refreshMetrics();
        s3Refresh();
        ec2Refresh();
        loadFruits();
        ddbRefresh();
        sqsRefresh();
        loadIAM();
        loadLogs();

        // Auto-refresh metrics every 10s
        setInterval(refreshMetrics, 10000);
    }
});
