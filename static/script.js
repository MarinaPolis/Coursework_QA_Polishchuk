const API_BASE = "/api";
let goodsCache = []; 
let tempOrderItems = [];

function showToast(message, type = 'success') {
    const toastEl = document.getElementById('liveToast');
    const toastBody = document.getElementById('toastBody');
    const toastTitle = document.getElementById('toastTitle');
    
    toastBody.textContent = message;
    toastEl.className = `toast align-items-center text-white bg-${type} border-0`;
    toastTitle.textContent = type === 'success' ? 'Успіх' : 'Увага';
    
    const btnClose = toastEl.querySelector('.btn-close');
    btnClose.className = 'btn-close btn-close-white me-2 m-auto';

    const toast = new bootstrap.Toast(toastEl);
    toast.show();
}

function escapeHtml(text) {
    if (!text) return "";
    return text
        .toString()
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function updateStats(goods, orders) {
    document.getElementById('totalGoodsCount').textContent = goods.length;
    const activeOrders = orders.filter(o => o.status !== 'Cancelled' && o.status !== 'Completed').length;
    document.getElementById('activeOrdersCount').textContent = activeOrders;
    const totalValue = goods.reduce((sum, g) => sum + (g.price * g.quantity_in_stock), 0);
    document.getElementById('totalStockValue').textContent = `$${totalValue.toFixed(2)}`;
}

// Функція для "людського" показу помилок
async function handleApiError(res) {
    try {
        const err = await res.json();
        console.error("API Error:", err);

        // 1. Якщо це список помилок від Pydantic (валідація)
        if (Array.isArray(err)) {
            let msg = "Помилка валідації:\n";
            err.forEach(e => {
                // ▼▼▼ ВИПРАВЛЕННЯ ТУТ ▼▼▼
                // Беремо останній елемент масиву loc, це і є назва поля
                const fieldName = e.loc[e.loc.length - 1]; 
                msg += `- Поле '${fieldName}': ${e.msg}\n`;
                // ▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲
            });
            showToast(msg, "danger");
        } 
        // 2. Якщо це наша кастомна помилка (наприклад, з репозиторію)
        else if (err.error) {
            showToast(err.error, "danger");
        } 
        // 3. Інше
        else {
            showToast("Невідома помилка: " + JSON.stringify(err), "danger");
        }
    } catch (e) {
        showToast("Критична помилка сервера: " + res.statusText, "danger");
    }
}

setInterval(() => {
    document.getElementById('clock').textContent = new Date().toLocaleTimeString();
}, 1000);

const searchInput = document.getElementById('searchGoods');

if (searchInput) {
    searchInput.addEventListener('input', (e) => {
        const value = e.target.value.toLowerCase().trim();

        const filteredGoods = goodsCache.filter(goods => {
            return goods.name.toLowerCase().includes(value) || 
                   goods.id.toLowerCase().includes(value);
        });
        renderGoods(filteredGoods);
    });
}
async function loadGoods() {
    try {
        const res = await fetch(`${API_BASE}/goods?t=${Date.now()}`);

        if (!res.ok) throw new Error("Не вдалося завантажити товари");

        const goods = await res.json();
        goodsCache = goods;
        renderGoods(goods);
        updateSelectOptions(goods, 'm_orderGoodsSelect'); 
        updateSelectOptions(goods, 'e_orderGoodsSelect'); 
        
        console.log("Товари оновлено. Кількість:", goods.length);
        
        return goods;
    } catch (e) { console.error(e); }
}

function renderGoods(goods) {
    const tbody = document.getElementById("goodsTableBody");
    tbody.innerHTML = "";

    goods.forEach(g => {
        const safeName = escapeHtml(g.name);
        const safeId = escapeHtml(g.id);

        const row = `
            <tr>
                <td>
                    <div class="fw-bold">${safeName}</div>
                    <span class="goods-id">${safeId}</span>
                </td>
                <td>$${g.price}</td>
                <td>
                    <span class="badge ${g.quantity_in_stock < 10 ? 'bg-danger' : 'bg-success'}">
                        ${g.quantity_in_stock} шт.
                    </span>
                </td>
                <td class="text-end">
                     <button class="btn btn-outline-warning btn-sm me-1" onclick="openEditGoods('${safeId}')">
                        <i class="fa-solid fa-pen"></i>
                    </button>
                    <button class="btn btn-outline-danger btn-sm" onclick="deleteGoods('${safeId}')">
                        <i class="fa-solid fa-trash"></i>
                    </button>
                </td>
            </tr>
        `;
        tbody.innerHTML += row;
    });
}

function openEditGoods(id) {
    const item = goodsCache.find(g => g.id === id);
    if(!item) return;
    document.getElementById('e_goodsId').value = item.id;
    document.getElementById('e_goodsName').value = item.name;
    document.getElementById('e_goodsDesc').value = item.description || "";
    document.getElementById('e_goodsPrice').value = item.price;
    document.getElementById('e_goodsQty').value = item.quantity_in_stock;
    new bootstrap.Modal(document.getElementById('editGoodsModal')).show();
}

async function saveEditedGoods() {
    const id = document.getElementById('e_goodsId').value;
    const data = {
        name: document.getElementById('e_goodsName').value,
        description: document.getElementById('e_goodsDesc').value,
        price: parseFloat(document.getElementById('e_goodsPrice').value),
        quantity_in_stock: parseInt(document.getElementById('e_goodsQty').value)
    };

    const res = await fetch(`${API_BASE}/goods/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    });

    if(res.ok) {
        showToast("Товар оновлено");
        bootstrap.Modal.getInstance(document.getElementById('editGoodsModal')).hide();
        loadAll();
    } else { handleApiError(res); }
}

async function createGoods() {
    const modalEl = document.getElementById('addGoodsModal');
    const data = {
        name: document.getElementById("m_goodsName").value,
        description: document.getElementById("m_goodsDesc").value,
        price: parseFloat(document.getElementById("m_goodsPrice").value),
        quantity_in_stock: parseInt(document.getElementById("m_goodsQty").value)
    };
    const res = await fetch(`${API_BASE}/goods`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    });
    if (res.ok) {
        showToast("Товар додано");
        bootstrap.Modal.getInstance(modalEl).hide();
        document.getElementById('goodsForm').reset();
        loadAll();
    } else { handleApiError(res); }
}

async function deleteGoods(id) {
    if(!confirm("Видалити товар?")) return;
    const res = await fetch(`${API_BASE}/goods/${id}`, { method: "DELETE" });
    if(res.ok) { showToast("Товар видалено"); loadAll(); } 
    else { handleApiError(res); }
}

async function deleteAllGoods() {
    if(!confirm("Видалити ВСІ товари?")) return;
    const res = await fetch(`${API_BASE}/goods`, { method: "DELETE" });
    if(res.ok) { showToast("Очищено", "warning"); loadAll(); }
}

// --- ORDERS ---
function updateSelectOptions(goods, elId) {
    const select = document.getElementById(elId);
    if(!select) return;
    select.innerHTML = '';
    goods.forEach(g => {
        const opt = document.createElement('option');
        opt.value = g.id;
        opt.text = `${g.name} (Склад: ${g.quantity_in_stock})`;
        if(g.quantity_in_stock <= 0) opt.disabled = true;
        select.appendChild(opt);
    });
}

async function loadOrders() {
    try {
        const res = await fetch(`${API_BASE}/orders`);
        const orders = await res.json();
        renderOrders(orders);
        return orders;
    } catch (e) { console.error(e); }
}

function getStatusBadge(status) {
    const map = {
        'Pending': 'bg-warning text-dark',
        'Paid': 'bg-info text-white',
        'Shipped': 'bg-primary',
        'Completed': 'bg-success',
        'Cancelled': 'bg-secondary'
    };
    return map[status] || 'bg-secondary';
}

function renderOrders(orders) {
    const tbody = document.getElementById("ordersTableBody");
    tbody.innerHTML = "";

    orders.forEach(o => {
        const isCancelled = o.status === 'Cancelled';
        const isPending = o.status === 'Pending';
        
        const editBtnClass = isPending ? 'btn-outline-warning' : 'btn-outline-secondary';
        const editDisabled = !isPending ? 'disabled' : '';
        const selectDisabled = isCancelled ? 'disabled' : '';
        const safeCustomerName = escapeHtml(o.customer_name);
        let itemsHtml = o.items.map(i => `<small>ID: ${escapeHtml(i.goods_id).slice(0,6)}... (x${i.quantity})</small>`).join('<br>');

        const row = `
            <tr>
                <td>
                    <div class="fw-bold">${safeCustomerName}</div>
                    <small class="text-muted">${o.items.length} поз.</small>
                    <div class="mt-1 text-muted" style="font-size:0.7em">${itemsHtml}</div>
                </td>
                <td>
                    <select class="form-select form-select-sm badge ${getStatusBadge(o.status)}" 
                            style="width: 110px; border:none"
                            onchange="updateStatus('${o.id}', this.value)"
                            ${selectDisabled}>
                        <option value="Pending" ${o.status==='Pending'?'selected':''} class="bg-white text-dark">Pending</option>
                        <option value="Paid" ${o.status==='Paid'?'selected':''} class="bg-white text-dark">Paid</option>
                        <option value="Shipped" ${o.status==='Shipped'?'selected':''} class="bg-white text-dark">Shipped</option>
                        <option value="Completed" ${o.status==='Completed'?'selected':''} class="bg-white text-dark">Completed</option>
                        <option value="Cancelled" ${o.status==='Cancelled'?'selected':''} class="bg-white text-dark">Cancelled</option>
                    </select>
                </td>
                <td class="text-end">
                    <button class="btn ${editBtnClass} btn-sm me-1" 
                            onclick="openEditOrder('${o.id}', '${o.items[0]?.goods_id}', ${o.items[0]?.quantity})"
                            ${editDisabled} 
                            title="${isPending ? 'Редагувати' : 'Редагування заборонено'}">
                        <i class="fa-solid fa-pen"></i>
                    </button>
                    <button class="btn btn-outline-danger btn-sm" onclick="deleteOrder('${o.id}')">
                        <i class="fa-solid fa-xmark"></i>
                    </button>
                </td>
            </tr>
        `;
        tbody.innerHTML += row;
    });
}

function openEditOrder(id, currentGoodsId, currentQty) {
    document.getElementById('e_orderId').value = id;
    document.getElementById('e_orderGoodsSelect').value = currentGoodsId;
    document.getElementById('e_orderQty').value = currentQty;
    new bootstrap.Modal(document.getElementById('editOrderModal')).show();
}

async function saveEditedOrder() {
    const id = document.getElementById('e_orderId').value;
    const data = {
        items: [{
            goods_id: document.getElementById('e_orderGoodsSelect').value,
            quantity: parseInt(document.getElementById('e_orderQty').value)
        }]
    };
    const res = await fetch(`${API_BASE}/orders/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    });
    if(res.ok) {
        showToast("Замовлення оновлено");
        bootstrap.Modal.getInstance(document.getElementById('editOrderModal')).hide();
        loadAll();
    } else { handleApiError(res); }
}

function addItemToOrderList() {
    const select = document.getElementById('m_tempGoodsSelect');
    const goodsId = select.value;
    const goodsName = select.options[select.selectedIndex].text; 
    const qty = parseInt(document.getElementById('m_tempQty').value);

    if (!goodsId || isNaN(qty) || qty < 1) {
        showToast("Оберіть товар та кількість > 0", "warning");
        return;
    }

    const existing = tempOrderItems.find(i => i.goods_id === goodsId);
    if (existing) {
        existing.quantity += qty;
    } else {
        tempOrderItems.push({
            goods_id: goodsId,
            name: goodsName, 
            quantity: qty
        });
    }

    renderTempOrderTable();
}

function renderTempOrderTable() {
    const tbody = document.getElementById('tempOrderTableBody');
    tbody.innerHTML = '';

    if (tempOrderItems.length === 0) {
        tbody.innerHTML = `<tr><td colspan="3" class="text-center text-muted small py-3">Список порожній</td></tr>`;
        return;
    }

    tempOrderItems.forEach((item, index) => {
        tbody.innerHTML += `
            <tr>
                <td>${item.name}</td>
                <td>${item.quantity}</td>
                <td class="text-end">
                    <button type="button" class="btn btn-link text-danger p-0" onclick="removeItemFromList(${index})">
                        <i class="fa-solid fa-xmark"></i>
                    </button>
                </td>
            </tr>
        `;
    });
}

function removeItemFromList(index) {
    tempOrderItems.splice(index, 1);
    renderTempOrderTable();
}

const createModalEl = document.getElementById('createOrderModal');
if (createModalEl) {
    createModalEl.addEventListener('show.bs.modal', () => {
        tempOrderItems = []; 
        document.getElementById('m_custName').value = '';
        document.getElementById('m_tempQty').value = 1;
        updateSelectOptions(goodsCache, 'm_tempGoodsSelect'); 
        renderTempOrderTable();
    });
}

async function createOrderMult() {
    const custName = document.getElementById('m_custName').value;

    if (!custName) {
        showToast("Введіть ім'я клієнта", "warning");
        return;
    }
    if (tempOrderItems.length === 0) {
        showToast("Додайте хоча б один товар!", "warning");
        return;
    }

    const itemsDto = tempOrderItems.map(i => ({
        goods_id: i.goods_id,
        quantity: i.quantity
    }));

    const data = {
        customer_name: custName,
        items: itemsDto
    };

    const modal = bootstrap.Modal.getInstance(document.getElementById('createOrderModal'));

    const res = await fetch(`${API_BASE}/orders`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    });

    if (res.ok) {
        showToast("Замовлення успішно створено!");
        modal.hide();
        loadAll(); 
    } else {
        handleApiError(res);
    }
}

async function updateStatus(id, newStatus) {
    const res = await fetch(`${API_BASE}/orders/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: newStatus })
    });

    if(res.ok) {
        showToast("Статус змінено");
        loadAll(); 
    } else {
        handleApiError(res);
        loadOrders(); 
    }
}

async function deleteOrder(id) {
    if(!confirm("Видалити замовлення?")) return;
    const res = await fetch(`${API_BASE}/orders/${id}`, { method: "DELETE" });
    if(res.ok) { showToast("Видалено", "warning"); loadAll(); }
    else { handleApiError(res); }
}

async function deleteAllOrders() {
    if(!confirm("Видалити ВСІ замовлення?")) return;
    const res = await fetch(`${API_BASE}/orders`, { method: "DELETE" });
    if(res.ok) { showToast("Очищено", "warning"); loadAll(); }
}

async function loadAll() {
    const [goods, orders] = await Promise.all([loadGoods(), loadOrders()]);
    updateStats(goods, orders);
}

loadAll();