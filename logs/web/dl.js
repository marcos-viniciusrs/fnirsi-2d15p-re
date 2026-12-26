// dl-station public page, served at /_api/asset/app (loaded by assets/page.html)
// Loaded by the shell's loader after the stylesheet; wait for the DOM if needed.
// DL_APP_READY tells the loader this really is the app (not an error page).
window.DL_APP_READY = true;
(function (start) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
    else start();
})(function () {
    'use strict';
    // All uploader-controlled text (names, readme) goes in via textContent /
    // setAttribute only. Never build HTML from data.
    var $ = function (id) { return document.getElementById(id); };
    var NS = 'http://www.w3.org/2000/svg';
    var view = {mode: '', dir: '', focus: '', query: '', entries: []};
    var sortKey = 'time', sortDir = -1; // default: newest first
    var seq = 0;
    // Data and downloads go to api.dl.sipeed.com, which is not behind the CDN,
    // so rate limits see the real client IP (as the old page did). Elsewhere
    // (local, api.dl itself) same origin. The port is kept for test setups.
    var API = /^(cn\.)?dl\.sipeed\.com$/.test(location.hostname) ?
        location.protocol + '//api.dl.sipeed.com' + (location.port ? ':' + location.port : '') : '';

    function icon(kind) {
        var s = document.createElementNS(NS, 'svg');
        s.setAttribute('aria-hidden', 'true');
        s.setAttribute('width', kind === 'dl' ? '16' : '20');
        s.setAttribute('height', kind === 'dl' ? '16' : '20');
        s.setAttribute('viewBox', '0 0 24 24');
        s.setAttribute('stroke-linejoin', 'round');
        var paths;
        if (kind === 'dir') {
            s.setAttribute('fill', '#FDECEC'); s.setAttribute('stroke', '#D23B3F'); s.setAttribute('stroke-width', '1.8');
            paths = ['M3 6h6l2 2h10v11H3z'];
        } else if (kind === 'dl') {
            s.setAttribute('fill', 'none'); s.setAttribute('stroke', '#D23B3F'); s.setAttribute('stroke-width', '2'); s.setAttribute('stroke-linecap', 'round');
            paths = ['M12 4v11', 'M7 10l5 5 5-5', 'M5 20h14'];
        } else if (kind === 'home') {
            s.setAttribute('width', '18'); s.setAttribute('height', '18');
            s.setAttribute('fill', 'none'); s.setAttribute('stroke', '#D23B3F'); s.setAttribute('stroke-width', '2'); s.setAttribute('stroke-linecap', 'round');
            paths = ['M3 11l9-7 9 7', 'M5 10v10h14V10'];
        } else {
            s.setAttribute('fill', 'none'); s.setAttribute('stroke', '#5F6670'); s.setAttribute('stroke-width', '1.8');
            paths = ['M6 3h8l5 5v13H6z', 'M14 3v5h5'];
        }
        for (var i = 0; i < paths.length; i++) {
            var p = document.createElementNS(NS, 'path');
            p.setAttribute('d', paths[i]);
            s.appendChild(p);
        }
        return s;
    }

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text != null) e.textContent = text;
        return e;
    }

    // long search-result paths may break after a "/"
    function nameText(name) {
        var sp = el('span');
        var parts = String(name).split('/');
        for (var i = 0; i < parts.length; i++) {
            sp.appendChild(document.createTextNode(i < parts.length - 1 ? parts[i] + '/' : parts[i]));
            if (i < parts.length - 1) sp.appendChild(el('wbr'));
        }
        return sp;
    }

    function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }

    // ---- page skeleton. Built here, not in the HTML shell: the shell is
    // cached by the CDN for a month, this script is not (/_api), so
    // markup changes ship without a CDN refresh. Constant content only.
    function h(tag, attrs, kids) {
        var isSvg = tag === 'svg' || tag === 'path' || tag === 'circle';
        var e = isSvg ? document.createElementNS(NS, tag) : document.createElement(tag);
        for (var k in attrs) {
            if (Object.prototype.hasOwnProperty.call(attrs, k)) e.setAttribute(k, attrs[k]);
        }
        for (var i = 0; kids && i < kids.length; i++) {
            e.appendChild(typeof kids[i] === 'string' ? document.createTextNode(kids[i]) : kids[i]);
        }
        return e;
    }
    function svgPaths(size, stroke, width, ds, extra) {
        var a = {'aria-hidden': 'true', width: size, height: size, viewBox: '0 0 24 24', fill: 'none', stroke: stroke, 'stroke-width': width, 'stroke-linecap': 'round', 'stroke-linejoin': 'round'};
        for (var k in extra || {}) a[k] = extra[k];
        return h('svg', a, ds.map(function (d) { return h('path', {d: d}); }));
    }
    function sortHead(cls, key, label) {
        return h('th', {scope: 'col', 'class': cls}, [h('button', {type: 'button', 'data-sort': key}, [label, h('span', {'class': 'arrow'})])]);
    }
    function ext(href, cls, text, rel) {
        return h('a', {'class': cls, href: href, target: '_blank', rel: rel || 'noopener'}, [text]);
    }
    function build() {
        var searchIcon = h('svg', {'aria-hidden': 'true', width: '18', height: '18', viewBox: '0 0 24 24', fill: 'none', stroke: '#5F6670', 'stroke-width': '2', 'stroke-linecap': 'round'}, [h('circle', {cx: '11', cy: '11', r: '7'}), h('path', {d: 'M20 20l-3.5-3.5'})]);
        var header = h('header', {'class': 'top'}, [h('div', {'class': 'wrap top-in'}, [
            h('a', {'class': 'brand', href: '/'}, [
                h('img', {src: '/_static/img/logo_1.svg', alt: 'Sipeed', width: '203', height: '26'}),
                h('span', {'class': 'brand-sub'}, ['下载站 · Downloads'])]),
            h('form', {'class': 'search', id: 'search', role: 'search', action: '/'}, [
                h('label', {'class': 'sr', 'for': 'q'}, ['搜索文件']),
                h('div', {'class': 'search-box'}, [searchIcon,
                    h('input', {id: 'q', name: 'q', type: 'search', placeholder: '搜索全部文件，多个词用空格分开', autocomplete: 'off', maxlength: '300', enterkeyhint: 'search'})]),
                h('button', {type: 'submit', 'class': 'btn-primary'}, ['搜索'])])])]);
        var main = h('main', {'class': 'wrap'}, [
            h('div', {'class': 'bar'}, [
                h('nav', {id: 'crumbs', 'class': 'crumbs', 'aria-label': '当前位置'}),
                h('button', {id: 'copy', type: 'button', 'class': 'btn-ghost', hidden: ''}, [
                    svgPaths('16', '#1F2328', '2', ['M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1', 'M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1']),
                    h('span', {}, ['复制', h('span', {'class': 'lbl-long'}, ['本目录']), '链接'])])]),
            h('section', {id: 'mirrors', 'class': 'card mirrors', 'aria-label': '大文件分流', hidden: ''}, [
                h('b', {}, ['大文件（≥10MB）分流 · Mirrors for large files']),
                ext('https://pan.baidu.com/s/1-r6V352TIN8eqiFEIsUQoA?pwd=yskz', '', '百度网盘 Baidu（提取码 yskz）'),
                ext('https://mega.nz/folder/A8g1Hb4J#WcuoqvbpasKlVB8-YEpWPA', '', 'MEGA')]),
            h('section', {id: 'focus', 'class': 'card focus', 'aria-label': '要下载的文件', hidden: ''}, [
                h('div', {'class': 'f-text'}, [
                    h('span', {'class': 'f-label'}, ['你打开的是一个大文件，点右侧按钮下载 · Large file']),
                    h('span', {'class': 'f-name', id: 'focus-name'}),
                    h('span', {'class': 'f-meta', id: 'focus-meta'})]),
                h('a', {id: 'focus-dl', 'class': 'dl solid', href: '/'}, [icon('dl'), '下载'])]),
            h('section', {id: 'readme', 'class': 'card readme', 'aria-label': 'readme.txt', hidden: ''}, [
                h('div', {'class': 'readme-h'}, [svgPaths('16', '#5F6670', '2', ['M6 3h8l5 5v13H6z', 'M9 13h6M9 17h6']), 'readme.txt']),
                h('div', {id: 'readme-body', 'class': 'readme-body'})]),
            h('div', {id: 'trunc', 'class': 'card note', role: 'status', hidden: ''}, ['结果太多，只显示前 500 条，请输入更多关键词 · Too many results, showing the first 500']),
            h('section', {'class': 'card list', 'aria-label': '文件列表'}, [
                h('div', {'class': 'scroll'}, [h('table', {}, [
                    h('thead', {}, [h('tr', {}, [
                        sortHead('c-name', 'name', '名称 Name'),
                        sortHead('c-size', 'size', '大小 Size'),
                        sortHead('c-time', 'time', '更新时间 Updated'),
                        h('th', {scope: 'col', 'class': 'c-act'}, [h('span', {'class': 'sr'}, ['操作'])])])]),
                    h('tbody', {id: 'rows'})])]),
                h('div', {id: 'state', 'class': 'state'}, ['加载中…'])])]);
        var toastEl = h('div', {id: 'toast', 'class': 'toast', role: 'status', 'aria-live': 'polite', hidden: ''}, [
            svgPaths('20', '#F6B3B5', '2', ['M12 3a9 9 0 1 0 9 9'], {id: 'toast-icon'}),
            h('div', {'class': 't-text'}, [h('span', {'class': 't-title', id: 'toast-title'}), h('span', {'class': 't-body', id: 'toast-body'})])]);
        var footer = h('footer', {}, [h('div', {'class': 'wrap foot'}, [
            h('span', {}, ['Copyright © 2020 ', ext('https://www.sipeed.com', 'org', 'Sipeed'), '. All rights reserved.']),
            ext('https://beian.miit.gov.cn/', 'icp', '粤ICP备19015433号-1', 'nofollow noopener')])]);
        var root = document.getElementById('app');
        clear(root);
        root.appendChild(header);
        root.appendChild(main);
        root.appendChild(toastEl);
        root.appendChild(footer);
    }
    build();

    // "a b/c" -> "a%20b/c"; never yields a protocol-relative "//host".
    function encPath(p) {
        return String(p).replace(/^\/+/, '').split('/').map(encodeURIComponent).join('/');
    }
    function dirHref(p) { return p ? '/' + encPath(p) + '/' : '/'; }
    function fileHref(p) { return '/' + encPath(p); }

    function decodePathname(pn) {
        return pn.split('/').map(function (s) {
            try { return decodeURIComponent(s); } catch (e) { return s; }
        }).join('/').replace(/^\/+|\/+$/g, '');
    }

    function fmtSize(n) {
        if (n < 1024) return n + ' Byte';
        var u = ['KB', 'MB', 'GB', 'TB'], i = -1;
        do { n /= 1024; i++; } while (n >= 1024 && i < u.length - 1);
        return n.toFixed(2) + ' ' + u[i];
    }

    // ---- toast
    var toastTimer = 0;
    function toast(title, body, ms, kind) { // kind: busy | ok | err
        clearTimeout(toastTimer);
        $('toast-title').textContent = title;
        $('toast-body').textContent = body || '';
        $('toast-body').hidden = !body;
        var ic = $('toast-icon');
        ic.setAttribute('class', kind === 'busy' ? 'spin' : '');
        ic.firstElementChild.setAttribute('d', kind === 'busy' ? 'M12 3a9 9 0 1 0 9 9' : kind === 'err' ? 'M12 5v9M12 18.5v.5' : 'M5 12.5l4.5 4.5L19 7.5');
        $('toast').hidden = false;
        if (ms) toastTimer = setTimeout(function () { $('toast').hidden = true; }, ms);
    }

    // ---- proof-of-work for large files: solved in a Web Worker in the
    // background as soon as a large file is on screen, so the click can
    // navigate synchronously (same tab, never a popup).
    var pow = (function () {
        var workerSrc = "var K=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];" +
            "function sha256hex(str){var b=unescape(encodeURIComponent(str)),l=b.length,n=((l+9+63)>>6)<<4,w=new Array(n).fill(0),i;for(i=0;i<l;i++)w[i>>2]|=b.charCodeAt(i)<<(24-(i&3)*8);w[l>>2]|=0x80<<(24-(l&3)*8);w[n-1]=l*8;" +
            "var h=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19],m=new Array(64);for(var j=0;j<n;j+=16){for(i=0;i<16;i++)m[i]=w[j+i];" +
            "for(i=16;i<64;i++){var x=m[i-15],y=m[i-2];m[i]=(((x>>>7|x<<25)^(x>>>18|x<<14)^(x>>>3))+m[i-7]+((y>>>17|y<<15)^(y>>>19|y<<13)^(y>>>10))+m[i-16])|0}" +
            "var a=h[0],c=h[1],d=h[2],e=h[3],f=h[4],g=h[5],k=h[6],o=h[7];for(i=0;i<64;i++){var t1=(o+((f>>>6|f<<26)^(f>>>11|f<<21)^(f>>>25|f<<7))+((f&g)^(~f&k))+K[i]+m[i])|0,t2=(((a>>>2|a<<30)^(a>>>13|a<<19)^(a>>>22|a<<10))+((a&c)^(a&d)^(c&d)))|0;o=k;k=g;g=f;f=(e+t1)|0;e=d;d=c;c=a;a=(t1+t2)|0}" +
            "h[0]=(h[0]+a)|0;h[1]=(h[1]+c)|0;h[2]=(h[2]+d)|0;h[3]=(h[3]+e)|0;h[4]=(h[4]+f)|0;h[5]=(h[5]+g)|0;h[6]=(h[6]+k)|0;h[7]=(h[7]+o)|0}" +
            "return h.map(function(v){return('00000000'+(v>>>0).toString(16)).slice(-8)}).join('')}" +
            "onmessage=function(ev){var c=ev.data;for(var n=0;n<=c.maxNumber;n++){if(sha256hex(c.salt+n)===c.challenge){postMessage(n);return}}postMessage(-1)};";
        var MAX_AGE = 4 * 60 * 1000; // challenges expire after 5 minutes
        var ready = null;
        function b64url(s) {
            return btoa(unescape(encodeURIComponent(s))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
        }
        function solve() {
            return fetch(API + '/_api/pow', {credentials: 'omit', cache: 'no-store'}).then(function (r) {
                if (!r.ok) throw new Error('pow ' + r.status);
                return r.json();
            }).then(function (c) {
                return new Promise(function (resolve, reject) {
                    var url = URL.createObjectURL(new Blob([workerSrc], {type: 'text/javascript'}));
                    var w = new Worker(url);
                    URL.revokeObjectURL(url);
                    w.onmessage = function (e) {
                        w.terminate();
                        if (e.data < 0) { reject(new Error('pow')); return; }
                        resolve(b64url(JSON.stringify({algorithm: c.algorithm, challenge: c.challenge, number: e.data, salt: c.salt, signature: c.signature})));
                    };
                    w.onerror = function (e) { w.terminate(); reject(e); };
                    w.postMessage(c);
                });
            });
        }
        function prepare() {
            if (ready && Date.now() - ready.at < MAX_AGE) return;
            var job = {at: Date.now(), code: ''};
            job.promise = solve().then(function (code) { job.code = code; return code; });
            job.promise.catch(function () { if (ready === job) ready = null; });
            ready = job;
        }
        function take() {
            prepare();
            var job = ready;
            ready = null;
            return job;
        }
        return {prepare: prepare, take: take};
    })();

    function download(e) {
        var job = pow.take();
        var go = function (code) {
            location.href = API + '/file/download?verify_code=' + code + '&file_url=' + encodeURIComponent(e.path).replace(/%2F/g, '/');
            toast('马上开始下载', e.name + ' · 浏览器已自动完成验证', 5000, 'ok');
            setTimeout(pow.prepare, 3000);
        };
        if (job.code) { go(job.code); return; }
        toast('正在验证，马上开始下载', e.name + ' · 浏览器自动完成验证，无需输入', 0, 'busy');
        job.promise.then(go, function () {
            toast('验证失败，请重试', 'Verification failed, please try again', 5000, 'err');
            setTimeout(pow.prepare, 1000);
        });
    }

    function plainClick(ev) {
        return ev.button === 0 && !ev.metaKey && !ev.ctrlKey && !ev.shiftKey && !ev.altKey;
    }

    function fileLink(a, e) {
        a.setAttribute('href', fileHref(e.path));
        if (e.large) {
            a.addEventListener('click', function (ev) {
                if (!plainClick(ev)) return;
                ev.preventDefault();
                download(e);
            });
        }
    }

    // ---- navigation
    function go(url) {
        history.pushState(null, '', url);
        load();
        window.scrollTo(0, 0);
    }
    function navLink(a, url) {
        a.setAttribute('href', url);
        a.addEventListener('click', function (ev) {
            if (!plainClick(ev)) return;
            ev.preventDefault();
            go(url);
        });
    }
    window.addEventListener('popstate', load);

    function crumbs() {
        var nav = $('crumbs');
        clear(nav);
        var home = el('a', 'home');
        home.setAttribute('aria-label', '根目录');
        var hi = icon('home');
        home.appendChild(hi);
        navLink(home, '/');
        nav.appendChild(home);
        if (view.mode === 'search') {
            nav.appendChild(el('span', 'sep', '/'));
            var h = el('span', 'here', '搜索 “' + view.query + '”');
            h.setAttribute('aria-current', 'page');
            nav.appendChild(h);
            nav.appendChild(el('span', 'count', view.entries.length + ' 项'));
            return;
        }
        if (!view.dir) {
            home.className = 'home on';
            hi.setAttribute('stroke', '#FFFFFF');
            var r = el('span', 'here', '全部产品资料');
            r.setAttribute('aria-current', 'page');
            nav.appendChild(r);
            return;
        }
        var parts = view.dir.split('/'), acc = '';
        for (var i = 0; i < parts.length; i++) {
            acc = acc ? acc + '/' + parts[i] : parts[i];
            nav.appendChild(el('span', 'sep', '/'));
            if (i === parts.length - 1) {
                var c = el('span', 'here', parts[i]);
                c.setAttribute('aria-current', 'page');
                nav.appendChild(c);
            } else {
                var a = el('a', '', parts[i]);
                navLink(a, dirHref(acc));
                nav.appendChild(a);
            }
        }
    }

    function linkify(node, text) {
        var re = /https?:\/\/[^\s<>"'，。；、！？）)\]]+/g, last = 0, m;
        while ((m = re.exec(text)) !== null) {
            if (m.index > last) node.appendChild(document.createTextNode(text.slice(last, m.index)));
            var a = el('a', '', m[0]);
            a.setAttribute('href', m[0]);
            a.setAttribute('target', '_blank');
            a.setAttribute('rel', 'noopener nofollow');
            node.appendChild(a);
            last = re.lastIndex;
        }
        if (last < text.length) node.appendChild(document.createTextNode(text.slice(last)));
    }

    function compare(a, b) {
        var r = 0;
        if (sortKey === 'name') r = a.name.localeCompare(b.name, 'en', {numeric: true, sensitivity: 'base'});
        else if (sortKey === 'size') r = (a.dir ? -1 : a.size) - (b.dir ? -1 : b.size);
        else r = a.mtime - b.mtime;
        if (r === 0 && sortKey !== 'name') r = a.name < b.name ? -1 : a.name > b.name ? 1 : 0;
        return r * sortDir;
    }

    function sortHeads() {
        var bs = document.querySelectorAll('th button[data-sort]');
        for (var i = 0; i < bs.length; i++) {
            var on = bs[i].getAttribute('data-sort') === sortKey;
            var th = bs[i].parentNode;
            if (on) th.setAttribute('aria-sort', sortDir < 0 ? 'descending' : 'ascending');
            else th.removeAttribute('aria-sort');
            bs[i].querySelector('.arrow').textContent = on ? (sortDir < 0 ? ' ↓' : ' ↑') : '';
        }
    }

    function rows() {
        var tb = $('rows');
        clear(tb);
        sortHeads();
        var list = view.entries.slice().sort(compare);
        var hl = null, anyLarge = false;
        for (var i = 0; i < list.length; i++) {
            var e = list[i];
            var tr = el('tr', e.dir ? 'dirrow' : '');
            var name = el('td', 'c-name');
            var a = el('a', e.dir ? 'nm dir' : 'nm');
            a.appendChild(icon(e.dir ? 'dir' : 'file'));
            a.appendChild(nameText(e.name));
            if (e.dir) navLink(a, dirHref(e.path));
            else fileLink(a, e);
            if (e.large) { a.appendChild(el('span', 'tag', '大文件')); anyLarge = true; }
            name.appendChild(a);
            tr.appendChild(name);
            tr.appendChild(el('td', 'c-size', e.dir ? '-' : fmtSize(e.size)));
            tr.appendChild(el('td', 'c-time', e.time));
            var act = el('td', 'c-act');
            if (!e.dir) {
                var b = el('a', 'dl');
                b.appendChild(icon('dl'));
                b.appendChild(document.createTextNode('下载'));
                b.setAttribute('aria-label', '下载 ' + e.name);
                fileLink(b, e);
                act.appendChild(b);
            }
            tr.appendChild(act);
            if (view.focus && !e.dir && e.name === view.focus) { tr.className += ' hl'; hl = tr; }
            tb.appendChild(tr);
        }
        if (anyLarge) pow.prepare();
        return hl;
    }

    function showState(text, homeLink) {
        var s = $('state');
        clear(s);
        s.appendChild(document.createTextNode(text));
        if (homeLink) {
            s.appendChild(document.createTextNode(' '));
            var a = el('a', '', '返回首页');
            navLink(a, '/');
            s.appendChild(a);
        }
        s.hidden = false;
    }

    function render() {
        crumbs();
        var isRoot = view.mode === 'dir' && !view.dir;
        $('mirrors').hidden = isRoot || view.mode === 'missing';
        $('copy').hidden = view.mode !== 'dir';
        $('trunc').hidden = !(view.mode === 'search' && view.truncated);
        var rb = $('readme-body');
        clear(rb);
        if (view.mode === 'dir' && view.readme) { linkify(rb, view.readme); $('readme').hidden = false; }
        else $('readme').hidden = true;
        var hl = rows();
        var fe = null;
        for (var i = 0; view.focus && i < view.entries.length; i++) {
            if (!view.entries[i].dir && view.entries[i].name === view.focus) fe = view.entries[i];
        }
        $('focus').hidden = !(fe && fe.large);
        if (fe && fe.large) {
            $('focus-name').textContent = fe.name;
            $('focus-meta').textContent = fmtSize(fe.size) + ' · ' + fe.time;
            var old = $('focus-dl'), fresh = old.cloneNode(true); // drop old listeners
            old.parentNode.replaceChild(fresh, old);
            fileLink(fresh, fe);
        }
        if (view.mode === 'missing') showState('找不到这个目录或文件。', true);
        else if (view.mode === 'error') showState('加载失败，请刷新重试。', false);
        else if (!view.entries.length) showState(view.mode === 'search' ? '没有找到名字里包含这些词的文件或目录。' : '该目录下暂无文件。', false);
        else $('state').hidden = true;
        if (hl && hl.scrollIntoView) hl.scrollIntoView({block: 'center'});
        var t = view.mode === 'search' ? '搜索 ' + view.query : (view.focus || view.dir.split('/').pop());
        document.title = (t ? t + ' - ' : '') + '下载站 - Sipeed';
    }

    function load() {
        var my = ++seq;
        var q = location.pathname === '/' ? (new URLSearchParams(location.search).get('q') || '').trim() : '';
        var path = decodePathname(location.pathname);
        $('q').value = q;
        clear($('rows'));
        showState('加载中…', false);
        var url = API + (q ? '/_api/search?q=' + encodeURIComponent(q) : '/_api/list?path=' + encodeURIComponent(path));
        fetch(url, {credentials: 'omit'}).then(function (r) {
            if (r.status === 404) return null;
            if (!r.ok) throw new Error('http ' + r.status);
            return r.json();
        }).then(function (j) {
            if (my !== seq) return;
            if (q) view = {mode: 'search', dir: '', focus: '', query: q, entries: j.entries || [], truncated: !!j.truncated};
            else if (j) view = {mode: 'dir', dir: j.path || '', focus: j.focus || '', readme: j.readme || '', entries: j.entries || []};
            else view = {mode: 'missing', dir: path, focus: '', entries: []};
            render();
        }, function () {
            if (my !== seq) return;
            view = {mode: 'error', dir: path, focus: '', entries: []};
            render();
        });
    }

    var heads = document.querySelectorAll('th button[data-sort]');
    for (var i = 0; i < heads.length; i++) {
        heads[i].addEventListener('click', function () {
            var k = this.getAttribute('data-sort');
            if (k === sortKey) sortDir = -sortDir;
            else { sortKey = k; sortDir = k === 'name' ? 1 : -1; }
            rows();
        });
    }

    $('search').addEventListener('submit', function (ev) {
        ev.preventDefault();
        var q = $('q').value.trim();
        if (q) go('/?q=' + encodeURIComponent(q));
        else if (view.mode === 'search') go('/');
    });

    function copyText(text) {
        if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
        return new Promise(function (resolve, reject) {
            var ta = el('textarea');
            ta.value = text;
            ta.setAttribute('readonly', '');
            ta.style.position = 'fixed';
            ta.style.opacity = '0';
            document.body.appendChild(ta);
            ta.select();
            var ok = false;
            try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
            document.body.removeChild(ta);
            if (ok) resolve(); else reject(new Error('copy'));
        });
    }
    $('copy').addEventListener('click', function () {
        var url = location.origin + dirHref(view.dir);
        copyText(url).then(function () {
            toast('已复制本目录链接', url, 3000, 'ok');
        }, function () {
            toast('复制失败，请手动复制', url, 8000, 'err');
        });
    });

    load();
});
