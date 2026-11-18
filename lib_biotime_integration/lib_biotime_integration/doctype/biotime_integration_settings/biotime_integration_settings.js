frappe.ui.form.on("BioTime Integration Settings", {
	refresh(frm) {
		frm.add_custom_button(__("مزامنة الآن"), () => {
			frappe.call({
				method: "sync_now",
				doc: frm.doc,
				freeze: true,
				freeze_message: __("جارٍ سحب حركات BioTime..."),
				callback: (response) => {
					if (!response.exc) {
						frappe.show_alert({
							message: __("اكتملت المزامنة. الحركات المستوردة: {0}", [response.message.imported || 0]),
							indicator: "green",
						});
						frm.reload_doc();
					}
				},
			});
		}, __("الحضور والمناوبات"));
	},
});
