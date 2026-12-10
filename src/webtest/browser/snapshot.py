"""Ghi DOM quan sát được, chứng cứ theo phạm vi và handle riêng cho đích thao tác."""

from uuid import uuid4
from weakref import WeakKeyDictionary

_SIGNALS = WeakKeyDictionary()
_OBSERVATIONS = WeakKeyDictionary()

_DOM = r"""
    const controls = 'a[href], button, input:not([type=hidden]), select, textarea, summary, '
        + '[contenteditable]:not([contenteditable=false]), [onclick], [tabindex]:not([tabindex="-1"]), '
        + '[role=button], [role=link], [role=checkbox], [role=radio], [role=combobox], '
        + '[role=textbox], [role=switch], [role=menuitem], [role=tab]';
    const headings = 'h1,h2,h3,h4,h5,h6,[role=heading]';
    const regions = 'article, aside, section, nav, header, footer, form, fieldset, main, '
        + '[role=dialog], [data-scope], [data-entity]';

    /** Chuẩn hóa khoảng trắng trong nhãn hiển thị. */
    function clean(text) {
        return String(text ?? '').replace(/\s+/g, ' ').trim();
    }

    /** Kiểm tra phần tử có hình hộp và đang được hiển thị. */
    function visible(el) {
        if (!el.isConnected || el.closest('[inert]')) return false;
        if (el.checkVisibility && !el.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})) return false;
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    }

    /** Đọc các nút văn bản trực tiếp mà không gom cả cây con. */
    function directText(el) {
        return clean([...el.childNodes].filter(node => node.nodeType === Node.TEXT_NODE)
            .map(node => node.textContent).join(' '));
    }

    /** Phân loại trường chứa thông tin đăng nhập hoặc giao hàng. */
    function privateKind(el) {
        const auto = (el.autocomplete || '').toLowerCase();
        const field = (el.name || '').toLowerCase();
        if (auto.split(/\s+/).includes('shipping') || el.closest('.review-address, .address-card')
            || (el.tagName === 'SELECT' && el.closest('form')?.querySelector('[autocomplete^="shipping "]'))) {
            return 'shipping';
        }
        if (el.type === 'password' || auto.includes('password') || field.includes('password')) return 'password';
        if (el.type === 'email' || auto === 'email' || field === 'email') return 'email';
        if (auto === 'username' || field === 'username' || field === 'user-name') return 'username';
        return '';
    }

    /** Tìm tên dựa trên nhãn ARIA, nhãn biểu mẫu và nội dung hiển thị. */
    function nameOf(el, interactive) {
        const refs = clean(el.getAttribute('aria-labelledby')).split(' ');
        const aria = refs.map(id => document.getElementById(id)?.textContent).filter(Boolean).join(' ');
        const labels = [...(el.labels || [])].map(label => directText(label) || clean(label.innerText)).join(' ');
        const text = interactive || el.matches(headings) ? el.innerText : directText(el);
        const inputButton = el.tagName === 'INPUT' && ['button', 'submit', 'reset'].includes(el.type);
        return clean(aria || el.getAttribute('aria-label') || labels || text || (inputButton && el.value)
            || el.getAttribute('title') || el.getAttribute('placeholder') || el.querySelector('img[alt]')?.alt || '');
    }

    /** Lấy tên vùng gần nhất để phân biệt các đích có cùng nhãn. */
    function scopeOf(el) {
        const sauceItem = (location.hostname === 'www.saucedemo.com' || document.body?.dataset?.appFixture === 'saucedemo')
            ? el.closest('.inventory_item, .cart_item') : null;
        if (sauceItem) {
            const itemName = sauceItem.querySelector('.inventory_item_name, [data-test="inventory-item-name"]');
            if (itemName && visible(itemName)) return clean(itemName.innerText);
        }
        for (let region = el.parentElement?.closest(regions); region; region = region.parentElement?.closest(regions)) {
            const heading = [...region.querySelectorAll(headings)].find(node => node.closest(regions) === region && visible(node));
            const label = region.getAttribute('data-scope') || region.getAttribute('data-entity')
                || region.getAttribute('aria-label') || heading?.innerText || region.querySelector(':scope > legend')?.innerText;
            if (label) return clean(label);
            if (['HEADER', 'FOOTER', 'NAV'].includes(region.tagName)) return region.tagName.toLowerCase();
        }
        const heading = document.querySelector('main h1, h1');
        return heading && visible(heading) ? clean(heading.innerText) : '';
    }

    /** Lấy vai trò, thao tác và định danh dùng lại lúc xác minh đích. */
    function describe(el) {
        if (!el.isConnected) return {connected: false};
        const tag = el.tagName.toLowerCase();
        const type = el.type || '';
        const interactive = el.matches(controls);
        const nativeRole = {
            a: 'link', button: 'button', select: el.multiple ? 'listbox' : 'combobox',
            textarea: 'textbox', summary: 'button', output: 'status',
            input: ({checkbox: 'checkbox', radio: 'radio', number: 'spinbutton',
                search: 'searchbox', button: 'button', reset: 'button', submit: 'button',
                image: 'button', range: 'slider'})[type] || 'textbox',
        };
        const role = el.getAttribute('role') || nativeRole[tag] || (el.matches(headings) ? 'heading' : 'text');
        const disabled = el.matches(':disabled') || Boolean(el.closest('[aria-disabled=true], [inert]'));
        const readOnly = el.readOnly || el.getAttribute('aria-readonly') === 'true';
        const fillable = ['email', 'number', 'password', 'search', 'tel', 'text', 'url',
            'date', 'time', 'datetime-local', 'month', 'week'].includes(type);
        const actions = [];
        if (interactive && !disabled) {
            actions.push('click');
            if (tag === 'select') actions.push('select');
            if (!readOnly && (el.isContentEditable || tag === 'textarea' || (tag === 'input' && fillable))) actions.push('fill');
            if (tag === 'input' && ['checkbox', 'radio'].includes(type)) actions.push('check');
            if (tag === 'input' && type === 'checkbox') actions.push('uncheck');
        }
        const name = nameOf(el, interactive);
        const scope = scopeOf(el);
        const href = el.closest('a[href], area[href]')?.href || '';
        const submit = Boolean(el.form && ['submit', 'image'].includes(type));
        const formAction = submit ? (el.hasAttribute('formaction') ? el.formAction : el.form.action) : '';
        const navigation = Boolean(href || submit || /^(đặt hàng|place order)$/i.test(name));
        const secretKind = privateKind(el);
        const fingerprint = {tag, role, name, scope, type, href, formAction,
            id: el.id, field: el.name || '', secretKind, documentUrl: location.href};
        return {connected: true, displayed: visible(el), disabled, interactive, actions, fingerprint, navigation};
    }
"""

_CAPTURE = "() => {" + _DOM + r"""
    /** Che thông tin nhạy cảm xuất hiện lại trong tên và văn bản. */
    function redact(value) {
        let safe = String(value ?? '');
        for (const secret of sensitive) {
            safe = safe === secret ? '[REDACTED]' : secret.length >= 4 ? safe.split(secret).join('[REDACTED]') : safe;
        }
        return safe.replace(/[A-Z0-9._%+-]+(?:@|%40)[A-Z0-9.-]+\.[A-Z]{2,}/gi, '[REDACTED]');
    }

    /** Che thông tin định danh và tham số bí mật trong địa chỉ công khai. */
    function redactUrl(value) {
        try {
            const url = new URL(value);
            url.username = '';
            url.password = '';
            for (const key of [...url.searchParams.keys()]) {
                if (/password|token|secret|email|phone|address|credential/i.test(key)) {
                    url.searchParams.set(key, '[REDACTED]');
                }
            }
            return redact(url.href);
        } catch {
            return redact(value);
        }
    }

    /** Nhận diện sản phẩm từ tên hiển thị trong giỏ hoặc đơn hàng. */
    function productKey(text) {
        if (/Samsung Galaxy S24 Ultra/i.test(text)) return 'samsung_s24_ultra';
        if (/iPhone 16/i.test(text)) return 'iphone_16';
        return '';
    }

    /** Gắn định danh bằng chứng và chuẩn hóa số tiền đang hiển thị. */
    function addEvidence(el, node) {
        if (el.matches('h1') && /\/vi\/cart\/?$/.test(location.pathname) && node.name === 'Giỏ hàng') {
            node.target_object = 'cart_heading';
        }
        if (/^h[1-6]$/.test(el.tagName.toLowerCase()) && /^(kiểm tra đơn hàng|review order)$/i.test(node.name)) {
            node.target_object = 'checkout_review_heading';
        }
        const cartRow = el.closest('article.cart-row');
        if (cartRow && el.matches('input[type=number]')) {
            const product = productKey(cartRow.querySelector('h3')?.innerText);
            if (product) node.target_object = 'cart_item_quantity_' + product;
        }
        const reviewRow = el.closest('.order-items .order-item');
        if (reviewRow && el.matches('span')) {
            const product = productKey(reviewRow.querySelector('strong')?.innerText);
            const quantity = node.name.match(/^(\d+)\s*[×x]\s*/i);
            if (product && quantity) {
                node.target_object = 'checkout_item_quantity_' + product;
                node.value = quantity[1];
            }
        }
        const summaryRow = el.parentElement;
        if (hasReview && el === summaryRow?.lastElementChild && summaryRow.matches('aside.summary .summary-row')) {
            const label = clean(summaryRow.firstElementChild?.innerText);
            const field = summaryRow.classList.contains('total') ? 'total'
                : /^(tạm tính|subtotal)$/i.test(label) ? 'subtotal'
                : /^(phí giao hàng|phí vận chuyển|vận chuyển|shipping(?: fee)?)$/i.test(label) ? 'shipping' : '';
            const amount = (node.value || '').replace(/[^\d-]/g, '');
            if (field && /^-?\d+$/.test(amount)) {
                node.target_object = 'checkout_' + field;
                node.name = label;
                node.value = amount;
            }
        }
        const declared = el.getAttribute('data-target-object');
        if (declared && /^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$/.test(declared)) node.target_object ||= declared;
        if (isSauceDemo) {
            const dt = el.getAttribute('data-test') || '';
            if (dt === 'add-to-cart-sauce-labs-bolt-t-shirt' || dt === 'remove-sauce-labs-bolt-t-shirt') {
                node.target_object = 'inventory_button_label_bolt_t_shirt';
                node.value = node.name;
            } else if (dt === 'add-to-cart-sauce-labs-bike-light' || dt === 'remove-sauce-labs-bike-light') {
                node.target_object = 'inventory_button_label_bike_light';
                node.value = node.name;
            } else if (dt === 'add-to-cart-sauce-labs-onesie' || dt === 'remove-sauce-labs-onesie') {
                node.target_object = 'inventory_button_label_onesie';
                node.value = node.name;
            } else if (dt === 'inventory-item-name' && /\/inventory-item\.html$/i.test(location.pathname)) {
                node.target_object = 'detail_item_name';
                node.value = node.name;
            } else if (dt === 'complete-header' && /\/checkout-complete\.html$/i.test(location.pathname)) {
                node.target_object = 'complete_header';
                node.value = node.name;
            }
        }
        if (node.target_object) node.present = true;
    }

    /** Ghi một bằng chứng tổng hợp dưới dạng nút chỉ đọc. */
    function addReadOnly(targetObject, name, value, scope) {
        nodes.push({node: {tag: 'meta', role: 'text', name, value, scope, actions: [],
            target_object: targetObject, present: true}, handleIndex: null});
    }

    /** Chỉ ghi bằng chứng tổng hợp; không cấp handle thao tác cho nó. */
    function addWitness(targetObject, name, value, scope, present, displayed, proof) {
        if (!/^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$/.test(targetObject)) return;
        nodes.push({node: {tag: 'meta', role: 'text', name: redact(name), value, scope: redact(scope),
            actions: [], target_object: targetObject, present, visible: displayed,
            proof: {...proof, scope: redact(proof.scope)}}, handleIndex: null});
    }

    /** Danh sách chỉ đầy đủ khi tải xong và mỗi dòng có định danh duy nhất. */
    function addCollection(targetObject, name, rows, scope, loaded, idOf) {
        const ids = rows.map(row => redact(idOf(row)));
        const complete = loaded && ids.every(Boolean) && new Set(ids).size === ids.length;
        addWitness(targetObject, name, rows.map(row => redact(clean(row.innerText))), scope, true, true,
            {kind: 'collection', scope, complete, total: rows.length, ids});
    }

    /** Vùng rỗng cao 0 vẫn quan sát được nếu không bị CSS hoặc thuộc tính ẩn. */
    function observableRegion(region) {
        if (!region?.isConnected || region.closest('[hidden],[inert]')) return false;
        for (let el = region; el; el = el.parentElement) {
            const style = getComputedStyle(el);
            if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') return false;
        }
        return true;
    }

    const sensitive = new Set([...document.querySelectorAll('input, select, textarea')]
        .filter(el => privateKind(el)).map(el => el.value).filter(Boolean));
    const isSauceDemo = location.hostname === 'www.saucedemo.com' || document.body?.dataset?.appFixture === 'saucedemo';
    const review = document.querySelector('.order-items');
    const hasReview = Boolean(review && visible(review));
    const nodes = [];
    const elements = [];
    for (const el of document.querySelectorAll('body *')) {
        if (el.matches('script, style, noscript, template, svg, svg *, option, optgroup')) continue;
        const interactive = el.matches(controls);
        if (!interactive && !el.matches(headings) && !directText(el)) continue;
        if (!interactive && (el.closest('.review-address, .address-card')
            || el.parentElement.closest('button, a[href], select'))) continue;
        const info = describe(el);
        if (!info.displayed) {
            // Có trong DOM nhưng bị ẩn khác với không có phần tử.
            const declared = el.getAttribute('data-target-object');
            if (declared) {
                const scope = scopeOf(el) || 'current_page';
                addWitness(declared, clean(el.getAttribute('aria-label') || el.textContent), null, scope,
                    true, false, {kind: 'presence', scope, complete: true});
            }
            continue;
        }
        const {tag, role, name, scope, href, secretKind} = info.fingerprint;
        let value = el.isContentEditable ? el.innerText : el.value ?? (interactive ? null : name);
        if (tag === 'input' && ['checkbox', 'radio'].includes(el.type)) value = String(el.checked);
        const node = {
            tag, role, name: redact(name).slice(0, 240), scope: redact(scope).slice(0, 160),
            value: value == null ? null : secretKind && value ? '[REDACTED]' : redact(value).slice(0, 240),
            actions: info.actions,
        };
        if (href) node.href = redactUrl(href);
        if (tag === 'select' && !secretKind) {
            node.options = [...el.options].filter(option => !option.disabled && !option.hidden
                && !option.closest('optgroup[disabled]')).map(option => ({
                    value: redact(option.value), label: redact(option.label),
                }));
        }
        addEvidence(el, node);
        if (el.hasAttribute('data-target-object')) {
            node.visible = true;
            node.proof = {kind: 'presence', scope: node.scope || 'current_page', complete: true};
        }
        const handleIndex = info.actions.length ? elements.push(el) - 1 : null;
        nodes.push({node, handleIndex, fingerprint: handleIndex === null ? null : info.fingerprint, navigation: info.navigation});
    }

    // Những vùng được khai báo có thể chứng minh phần tử vắng mặt mà không hỏi điều kiện ca.
    for (const region of document.querySelectorAll('[data-observation-region][data-loaded="true"]')) {
        const scope = clean(region.getAttribute('data-observation-region'));
        if (!scope || !observableRegion(region)) continue;
        const members = [...region.querySelectorAll('[data-object-key]')]
            .filter(el => el.closest('[data-observation-region]') === region);
        const keys = new Set(clean(region.getAttribute('data-expected-keys')).split(',').map(clean).filter(Boolean));
        members.forEach(el => keys.add(clean(el.getAttribute('data-object-key'))));
        for (const key of keys) {
            const matches = members.filter(el => el.getAttribute('data-object-key') === key);
            if (matches.length > 1) continue;
            const member = matches[0];
            addWitness(key, member ? clean(member.textContent) : key, null, scope, Boolean(member),
                Boolean(member && visible(member)), {kind: 'presence', scope, complete: true});
        }
    }
    for (const region of document.querySelectorAll('[data-collection]')) {
        const scope = 'current_page:' + clean(region.getAttribute('data-collection'));
        const rows = [...region.querySelectorAll('[data-row-id]')]
            .filter(el => el.closest('[data-collection]') === region);
        addCollection(clean(region.getAttribute('data-collection')), 'Danh sách kết quả', rows, scope,
            region.getAttribute('data-loaded') === 'true' && observableRegion(region), el => el.getAttribute('data-row-id'));
    }

    // AuraMart chỉ render vùng giỏ và product-grid sau khi tải dữ liệu xong.
    const main = document.querySelector('main') || document.body;
    const loading = [...main.querySelectorAll('.loading-state,[aria-busy="true"]')].some(visible);
    if (/\/vi\/cart\/?$/.test(location.pathname) && !loading) {
        const rows = [...main.querySelectorAll('article.cart-row')];
        const empty = [...main.querySelectorAll('.empty-state h2')]
            .some(el => visible(el) && /^(Giỏ hàng đang chờ những điều hữu ích\.|Your cart)/i.test(clean(el.innerText)));
        if (rows.length || empty) {
            const scope = 'current_page:cart';
            for (const key of ['samsung_s24_ultra', 'iphone_16']) {
                const matches = rows.filter(row => productKey(row.querySelector('h3')?.textContent) === key);
                if (matches.length > 1) continue;
                const row = matches[0];
                addWitness('cart_item_presence_' + key, key === 'samsung_s24_ultra' ? 'Samsung Galaxy S24 Ultra' : 'Apple iPhone 16',
                    null, scope, Boolean(row), Boolean(row && visible(row)), {kind: 'presence', scope, complete: true});
            }
        }
    }
    if (/\/vi\/products\/?$/.test(location.pathname)) {
        const catalog = main.querySelector('.catalog-products');
        const grid = catalog?.querySelector('.product-grid');
        if (catalog && grid) {
            const rows = [...grid.querySelectorAll('.product-card')];
            const catalogLoading = [...catalog.querySelectorAll('.loading-state,[aria-busy="true"],[role=alert]')].some(visible);
            addCollection('search_results', 'Danh sách kết quả', rows, 'current_page:catalog',
                !catalogLoading && observableRegion(grid), row => redactUrl(row.querySelector('h3 a[href]')?.href || ''));
        }
    }
    const fatal = [...document.querySelectorAll('[data-app-fatal="true"], h1')]
        .find(el => visible(el) && (el.getAttribute('data-app-fatal') === 'true'
            || clean(el.innerText) === 'Lỗi máy chủ thử nghiệm'));
    if (fatal) addWitness('application_fatal', 'Màn hình lỗi nghiêm trọng', redact(clean(fatal.innerText)),
        'current_page:application', true, true, {kind: 'presence', scope: 'current_page:application', complete: true});
    if (isSauceDemo) {
        const cartLink = document.querySelector('[data-test="shopping-cart-link"]');
        if (cartLink && observableRegion(cartLink)) {
            const badge = document.querySelector('[data-test="shopping-cart-badge"]');
            const badgeVisible = Boolean(badge && visible(badge));
            addWitness('cart_badge_count', 'Số lượng giỏ hàng', badgeVisible ? clean(badge.innerText) : null,
                'current_page:header', badgeVisible, badgeVisible,
                {kind: 'presence', scope: 'current_page:header', complete: true});
        }
        if (/\/inventory\.html$/i.test(location.pathname)) {
            const invList = document.querySelector('[data-test="inventory-list"]');
            addWitness('inventory_list', 'Danh sách sản phẩm', null, 'current_page:inventory',
                Boolean(invList), Boolean(invList && visible(invList)),
                {kind: 'presence', scope: 'current_page:inventory', complete: true});
            const firstItem = invList?.querySelector('.inventory_item');
            const firstName = firstItem?.querySelector('[data-test="inventory-item-name"]');
            const firstPrice = firstItem?.querySelector('[data-test="inventory-item-price"]');
            if (firstName && visible(firstName)) addReadOnly('first_item_name', 'Tên sản phẩm đầu', clean(firstName.innerText), 'Products');
            if (firstPrice && visible(firstPrice)) addReadOnly('first_item_price', 'Giá sản phẩm đầu', clean(firstPrice.innerText), 'Products');
        }
        if (/\/cart\.html$/i.test(location.pathname)) {
            const cartList = document.querySelector('[data-test="cart-list"]');
            if (cartList && observableRegion(cartList)) {
                const cartRows = [...cartList.querySelectorAll('.cart_item')];
                for (const [key, label] of [['onesie', 'Sauce Labs Onesie'], ['bike_light', 'Sauce Labs Bike Light']]) {
                    const row = cartRows.find(r => clean(r.querySelector('.inventory_item_name, [data-test="inventory-item-name"]')?.textContent) === label);
                    addWitness('cart_item_presence_' + key, label, null, 'current_page:cart',
                        Boolean(row), Boolean(row && visible(row)),
                        {kind: 'presence', scope: 'current_page:cart', complete: true});
                }
            }
        }
        if (/\/checkout-step-two\.html$/i.test(location.pathname)) {
            const summary = document.querySelector('[data-test="checkout-summary-container"]');
            addWitness('checkout_summary', 'Tóm tắt đơn hàng', null, 'current_page:checkout',
                Boolean(summary), Boolean(summary && visible(summary)),
                {kind: 'presence', scope: 'current_page:checkout', complete: true});
        }
        if (/\/checkout-step-one\.html$/i.test(location.pathname)) {
            const err = document.querySelector('[data-test="error"]');
            if (err && visible(err)) {
                addWitness('checkout_error_message', 'Thông báo lỗi', clean(err.innerText),
                    'Checkout: Your Information', true, true,
                    {kind: 'presence', scope: 'current_page:checkout', complete: true});
            }
        }
    }
    addReadOnly('page_path', 'Đường dẫn trang', redact(location.pathname), '');
    const signOut = nodes.some(({node}) => ['button', 'link'].includes(node.role) && /^(đăng xuất|sign out)$/i.test(node.name));
    const account = nodes.some(({node}) => ['heading', 'link'].includes(node.role)
        && /^(hồ sơ|profile|tài khoản|account)$/i.test(node.name));
    if (signOut && account) addReadOnly('account_logged_in', 'Phiên đăng nhập', true, 'Tài khoản');
    return {url: redactUrl(location.href), nodes, elements};
}"""

_PREFLIGHT = "(el) => {" + _DOM + r"""
    const info = describe(el);
    const form = el.form;
    if (!form || !info.connected) return info;
    const isSubmit = ['submit', 'image'].includes(el.type);
    const method = isSubmit && el.hasAttribute('formmethod') ? el.formMethod : form.method;
    const reactProps = Object.keys(form).find(key => key.startsWith('__reactProps$') || key.startsWith('__reactEventHandlers$'));
    const hasReactSubmit = reactProps && typeof form[reactProps]?.onSubmit === 'function';
    info.credentialFormReady = method === 'post' || Boolean(hasReactSubmit);
    info.credentialFormAction = form.action;
    info.credentialSubmit = isSubmit && [...form.elements]
        .some(field => field.tagName === 'INPUT' && ['email', 'username', 'password'].includes(privateKind(field)));
    return info;
}"""

# Khi chỉ chờ hiệu ứng, không cần truyền hàng chục ElementHandle qua giao thức.
_CAPTURE_READONLY = "() => { const result = (" + _CAPTURE + ")(); return {url: result.url, nodes: result.nodes.map(entry => entry.node)}; }"


def page_signals(page):
    """Theo dõi riêng sự kiện sập trang và lỗi JavaScript, chỉ lưu cờ."""
    if page not in _SIGNALS:
        signals = {"crash": False, "pageerror": False}

        def on_crash(*_args):
            """Đánh dấu sự kiện sập trang từ trình duyệt."""
            signals["crash"] = True

        def on_pageerror(*_args):
            """Đánh dấu lỗi JavaScript mà không giữ nội dung lỗi."""
            signals["pageerror"] = True

        page.on("crash", on_crash)
        page.on("pageerror", on_pageerror)
        _SIGNALS[page] = signals
    return _SIGNALS[page]


def current_observation(page):
    """Lấy mã snapshot mới nhất của trang để chặn lệnh cũ."""
    observation_id, _ = _OBSERVATIONS.get(page, (None, ""))
    return observation_id


def capture_snapshot(page, *, timeout_ms=None, with_targets=True):
    """Chụp DOM công khai cùng tham chiếu riêng của các đích thao tác."""
    signals = page_signals(page)
    observation_id = f"obs-{uuid4().hex}"
    nodes = []
    target_map = {}
    _, url = _OBSERVATIONS.get(page, (None, ""))
    if not signals["crash"]:
        script = _CAPTURE if with_targets else _CAPTURE_READONLY
        if timeout_ms is None:
            bundle = page.evaluate_handle(script)
        else:
            if timeout_ms <= 0:
                raise ValueError("Ngân sách chụp DOM phải lớn hơn 0")
            bundle = page.wait_for_function(script, timeout=timeout_ms)
        if not with_targets:
            # Dùng nhánh chỉ đọc khi Oracle đang chờ; không chuyển handle qua giao thức.
            try:
                result = bundle.json_value()
                url = result['url']
                nodes = result['nodes']
                for number, node in enumerate(nodes, start=1):
                    node['target_id'] = f'n-{number}'
                    if 'proof' in node:
                        node['proof']['observation_id'] = observation_id
                        node['source_observation_id'] = observation_id
            finally:
                bundle.dispose()
            _OBSERVATIONS[page] = (observation_id, url)
            return {'observation_id': observation_id, 'url': url, 'nodes': nodes, 'signals': dict(signals)}, {}
        parts = bundle.get_properties()
        elements = parts["elements"].get_properties()
        try:
            url = parts["url"].json_value()
            for number, entry in enumerate(parts["nodes"].json_value(), start=1):
                target_id = f"n-{number}"
                node = entry["node"]
                node["target_id"] = target_id
                if "proof" in node:
                    node["proof"]["observation_id"] = observation_id
                    node["source_observation_id"] = observation_id
                nodes.append(node)
                # Công khai mã đích; handle và dấu nhận dạng chỉ dùng trong trình thực thi.
                if entry["handleIndex"] is not None:
                    target_map[target_id] = {
                        "handle": elements[str(entry["handleIndex"])].as_element(),
                        "observation_id": observation_id,
                        "fingerprint": entry["fingerprint"],
                        "actions": tuple(node["actions"]),
                        "navigation": entry["navigation"],
                    }
        finally:
            for part in parts.values():
                part.dispose()
            bundle.dispose()
    _OBSERVATIONS[page] = (observation_id, url)
    return {"observation_id": observation_id, "url": url, "nodes": nodes, "signals": dict(signals)}, target_map
