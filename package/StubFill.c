/* first-pass fill (curated): only symbols with no implementation in this tree.
 * Types follow the weak_import declarations in kits/pipa so callers never read
 * a function's code bytes as data (the old void f(void) form did exactly that). */
__attribute__((weak)) unsigned int ath11k_debug_mask = 0;
__attribute__((weak)) void nw_board_mac(void) { }
__attribute__((weak)) void nw_wifi_bss_get(void) { }
__attribute__((weak)) void nw_wifi_connect(void) { }
__attribute__((weak)) void nw_wifi_disconnect(void) { }
__attribute__((weak)) void nw_wifi_power(void) { }
__attribute__((weak)) void nw_wifi_scan(void) { }
__attribute__((weak)) void nw_wifi_scan_frequencies(void) { }
__attribute__((weak)) void pipa_eth_apply_mac(void) { }
__attribute__((weak)) void pipa_eth_ifname(void) { }
__attribute__((weak)) void pipa_eth_rx_flush(void) { }
__attribute__((weak)) void pipa_eth_rx_frame(void) { }
__attribute__((weak)) void pipa_eth_rx_packet(void) { }
__attribute__((weak)) void pipa_eth_set_link(void) { }
__attribute__((weak)) void pipa_eth_set_mac(void) { }
__attribute__((weak)) void pipa_gpu_submit_ibs(void) { }
__attribute__((weak)) void pipa_gpu_wait_fence(void) { }

/* auto-filled for the platform archive bisect (no platform-extra when these are stubs) */
__attribute__((weak)) void pipa_adsp_fw_close(void) { }
__attribute__((weak)) void pipa_adsp_fw_open(void) { }
__attribute__((weak)) void pipa_adsp_fw_read(void) { }
__attribute__((weak)) void qbt_transport_active(void) { }
__attribute__((weak)) void qbt_transport_boot_result(void) { }
__attribute__((weak)) void qbt_transport_init(void) { }
__attribute__((weak)) void qbt_transport_power_result(void) { }
__attribute__((weak)) void qbt_transport_receive(void) { }
__attribute__((weak)) void qbt_transport_tx_pending(void) { }
__attribute__((weak)) void qbt_transport_tx_take(void) { }
__attribute__((weak)) void qcom_cmd_db_find(void) { }
__attribute__((weak)) void qcom_glink_channel(void) { }
__attribute__((weak)) void qcom_glink_init(void) { }
__attribute__((weak)) void qcom_glink_poll(void) { }
__attribute__((weak)) void qcom_glink_send(void) { }
__attribute__((weak)) void qcom_glink_set_rx(void) { }
__attribute__((weak)) void qcom_mdt_metadata(void) { }
__attribute__((weak)) void qcom_mdt_metadata_size(void) { }
__attribute__((weak)) void qcom_mdt_parse(void) { }
__attribute__((weak)) void qcom_mdt_place(void) { }
__attribute__((weak)) void qcom_mdt_span(void) { }
__attribute__((weak)) void qcom_qmp_abandon(void) { }
__attribute__((weak)) void qcom_qmp_init(void) { }
__attribute__((weak)) void qcom_qmp_send(void) { }
__attribute__((weak)) void qcom_qmp_step(void) { }
__attribute__((weak)) void qcom_rpmh_active_request(void) { }
__attribute__((weak)) void qcom_rpmh_finish(void) { }
__attribute__((weak)) void qcom_rpmh_level_index(void) { }
__attribute__((weak)) void qcom_rsc_layout(void) { }
__attribute__((weak)) void qcom_smem_alloc(void) { }
__attribute__((weak)) void qcom_smem_find(void) { }
__attribute__((weak)) void qcom_smem_partition(void) { }
__attribute__((weak)) void qcom_smp2p_add_entry(void) { }
__attribute__((weak)) void qcom_smp2p_check_in(void) { }
__attribute__((weak)) void qcom_smp2p_find_in(void) { }
__attribute__((weak)) void qcom_smp2p_in_value(void) { }
__attribute__((weak)) void qcom_smp2p_init_out(void) { }
__attribute__((weak)) void qcom_smp2p_service(void) { }

#if !defined(XNU_SW_PAC)
__attribute__((weak)) volatile unsigned int pipa_cpu_active_mask = 0xFFu;
__attribute__((weak)) _Bool sheng_sched_has_active_gpu_render(void) { return 0; }
#endif
