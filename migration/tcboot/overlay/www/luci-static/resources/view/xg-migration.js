'use strict';
'require view';
'require rpc';
'require poll';
'require ui';

const calls = Object.fromEntries(['preflight', 'start', 'status'].map(method => [
	method, rpc.declare({ object: 'xg-migration', method })
]));

return view.extend({
	render() {
		let ready = false;
		let running = false;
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
			E('p', {}, _('适用于 tcboot 过渡版。请先备份，再预检。安装新系统将在 pbs05 恢复页继续。')),
			check, ' ', migrate, status, output
		]);
	},

	handleSave: null,
	handleSaveApply: null,
	handleReset: null
});
