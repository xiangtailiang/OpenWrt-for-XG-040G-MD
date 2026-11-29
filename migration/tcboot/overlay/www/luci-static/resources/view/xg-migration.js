'use strict';
'require view';
'require rpc';
'require poll';
'require ui';

const calls = Object.fromEntries(['preflight', 'start', 'status', 'read_mac'].map(method => [
	method, rpc.declare({ object: 'xg-migration', method })
]));

return view.extend({
	async load() {
		try {
			const result = await calls.read_mac();
			return result.mac || '';
		} catch (err) {
			return '';
		}
	},

	render(mac) {
		let ready = false;
		let running = false;
		const hasFactoryMac = Boolean(mac);
		if (!hasFactoryMac) {
			const address = crypto.getRandomValues(new Uint8Array(6));
			address[0] = (address[0] & 0xfc) | 0x02;
			mac = Array.from(address, byte => byte.toString(16).padStart(2, '0')).join(':');
		}
		const macInput = E('input', {
			'id': 'recovery-mac',
			'class': 'cbi-input-text',
			'type': 'text',
			'value': mac,
			'placeholder': '02:11:22:33:44:55',
			'spellcheck': 'false',
			'autocomplete': 'off'
		});
		const riStatus = E('p', { 'role': 'status' }, hasFactoryMac
			? _('已从旧 U-Boot 环境读取本机网口 MAC，请核对后下载。')
			: _('未读到原厂 MAC，已生成本地单播地址。请下载并保存 ri.bin，日后使用同一份文件。你也可以改为机身标签上的 MAC。'));
		const downloadRI = E('button', { 'class': 'btn', 'type': 'button', 'click': () => {
			const value = macInput.value.trim();
			if (!/^(?:[0-9a-f]{12}|(?:[0-9a-f]{2}:){5}[0-9a-f]{2}|(?:[0-9a-f]{2}-){5}[0-9a-f]{2})$/i.test(value)) {
				riStatus.textContent = _('请输入有效的 6 字节 MAC 地址。');
				return;
			}

			const address = Uint8Array.from(value.replace(/[:-]/g, '').match(/../g), byte => parseInt(byte, 16));
			if ((address[0] & 1) || address.every(byte => byte === 0)) {
				riStatus.textContent = _('请输入有效的单播 MAC 地址。');
				return;
			}

			const ri = new Uint8Array(0x40000).fill(0xff);
			ri.set(address, 0x3e);
			const url = URL.createObjectURL(new Blob([ri], { type: 'application/octet-stream' }));
			const link = E('a', { 'href': url, 'download': 'ri.bin' });
			document.body.appendChild(link);
			link.click();
			link.remove();
			setTimeout(() => URL.revokeObjectURL(url), 1000);
			riStatus.textContent = _('已请求下载 ri.bin。请确认文件已保存到电脑，再迁移引导。');
		} }, _('下载 ri.bin'));
		const output = E('pre', { 'style': 'white-space: pre-wrap' });
		const status = E('p', {}, _('请先运行只读预检。'));
		const check = E('button', { 'class': 'btn', 'click': async () => {
			ready = false;
			check.disabled = migrate.disabled = true;
			try {
				const result = await calls.preflight();
				output.textContent = result.output || '';
				ready = result.phase === 'ready';
				status.textContent = ready ? _('预检通过。') : _('预检未通过，迁移已停止。');
			} catch (err) {
				status.textContent = _('预检请求失败。') + ' ' + err.message;
			} finally {
				check.disabled = false;
				migrate.disabled = !ready;
			}
		} }, _('只读预检'));
		const migrate = E('button', { 'class': 'btn cbi-button-negative', 'click': () => {
			if (!ready || running)
				return;

			ui.showModal(_('确认写入 pbs05 U-Boot'), [
				E('p', {}, _('请先确认电脑上已保存本机原厂 RI 或下载的 ri.bin，重建 UBI 后需要写回。')),
				E('p', {}, _('将覆盖现有启动区并自动重启。写入期间请勿断电。重启后请通过网线访问 http://192.168.0.1/。')),
				E('button', { 'class': 'btn', 'click': ui.hideModal }, _('取消')),
				' ',
				E('button', { 'class': 'btn cbi-button-negative', 'click': async () => {
					ui.hideModal();
					ready = false;
					running = true;
					check.disabled = migrate.disabled = true;
					try {
						const result = await calls.start();
						status.textContent = result.output || '';
						if (result.phase === 'failed')
							output.textContent = result.output || '';
					} catch (err) {
						status.textContent = _('无法确认请求结果。请勿重复提交或断电，等待设备状态。');
					}
				} }, _('确认写入'))
			]);
		} }, _('一键迁移引导'));
		migrate.disabled = true;

		poll.add(async () => {
			try {
				const result = await calls.status();
				if (result.phase === 'idle')
					return;
				running = true;
				check.disabled = migrate.disabled = true;
				output.textContent = result.output || '';
				const phases = {
					writing: _('正在写入和校验引导。'),
					verified: _('写入及读回校验通过。设备即将重启。'),
					failed: _('写入未完成。保持供电，不要重启或重复操作。')
				};
				status.textContent = phases[result.phase] || result.phase;
			} catch (err) {
				if (running)
					status.textContent = _('连接已断开。若设备已重启，请检查恢复页；若状态不明，请保持供电。');
			}
		}, 2);

		return E('div', {}, [
			E('h2', {}, _('XG-040G-MD 引导迁移')),
			E('h3', {}, _('准备恢复页的 RI')),
			E('p', {}, _('有本机原厂 RI 时优先使用原件。缺少原件时，下载只包含网口 MAC 的最小 RI。重建 UBI 后、首次重启前，在恢复页的「板级数据 → ri」写回。')),
			E('label', { 'for': 'recovery-mac' }, _('本机网口 MAC')), ' ',
			macInput, ' ', downloadRI, riStatus,
			E('h3', {}, _('预检并迁移引导')),
			check, ' ', migrate, status, output
		]);
	},

	handleSave: null,
	handleSaveApply: null,
	handleReset: null
});
