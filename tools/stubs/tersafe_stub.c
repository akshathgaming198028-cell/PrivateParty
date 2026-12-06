/* Stub for lib/armeabi-v7a/libtersafe2.so (Tencent TERSAFE anti-cheat).
 * Exports the same symbol names so every loader and JNI lookup still succeeds.
 * Every function does nothing and returns 0; JNI_OnLoad reports JNI 1.4. No TERSAFE code runs. */
char g_AllTssExportFunc[1024] __attribute__((used));
char g_TssGame[1024] __attribute__((used));
int stub_JNI_OnLoad(void *vm, void *reserved) { (void)vm; (void)reserved; return 0x10004; }
int stub_JNI_OnLoad_export(void *vm, void *reserved) __asm__("JNI_OnLoad");
int stub_JNI_OnLoad_export(void *vm, void *reserved) { return stub_JNI_OnLoad(vm, reserved); }
int stub_0(void) __asm__("GetTssExportFunc2");
int stub_0(void) { return 0; }
int stub_1(void) __asm__("Java_com_tencent_tp_TssSdk_forceExit");
int stub_1(void) { return 0; }
int stub_2(void) __asm__("Java_com_tencent_tp_TssSdk_getsdkantidata");
int stub_2(void) { return 0; }
int stub_3(void) __asm__("Java_com_tencent_tp_TssSdk_hasMatchRate");
int stub_3(void) { return 0; }
int stub_4(void) __asm__("Java_com_tencent_tp_TssSdk_init");
int stub_4(void) { return 0; }
int stub_5(void) __asm__("Java_com_tencent_tp_TssSdk_isAppOnFrontend");
int stub_5(void) { return 0; }
int stub_6(void) __asm__("Java_com_tencent_tp_TssSdk_isRookitRunning");
int stub_6(void) { return 0; }
int stub_7(void) __asm__("Java_com_tencent_tp_TssSdk_isToastEnabled");
int stub_7(void) { return 0; }
int stub_8(void) __asm__("Java_com_tencent_tp_TssSdk_loadConfig");
int stub_8(void) { return 0; }
int stub_9(void) __asm__("Java_com_tencent_tp_TssSdk_loadMalwareScanInfo");
int stub_9(void) { return 0; }
int stub_10(void) __asm__("Java_com_tencent_tp_TssSdk_loadMessageBoxInfo");
int stub_10(void) { return 0; }
int stub_11(void) __asm__("Java_com_tencent_tp_TssSdk_loadRootkitTipStr");
int stub_11(void) { return 0; }
int stub_12(void) __asm__("Java_com_tencent_tp_TssSdk_onruntimeinfo");
int stub_12(void) { return 0; }
int stub_13(void) __asm__("Java_com_tencent_tp_TssSdk_senddatatosdk");
int stub_13(void) { return 0; }
int stub_14(void) __asm__("Java_com_tencent_tp_TssSdk_senddatatosvr");
int stub_14(void) { return 0; }
int stub_15(void) __asm__("Java_com_tencent_tp_TssSdk_setcancelupdaterootkit");
int stub_15(void) { return 0; }
int stub_16(void) __asm__("Java_com_tencent_tp_TssSdk_setgamestatus");
int stub_16(void) { return 0; }
int stub_17(void) __asm__("Java_com_tencent_tp_TssSdk_setrootkittipstate");
int stub_17(void) { return 0; }
int stub_18(void) __asm__("Java_com_tencent_tp_TssSdk_setsenddatatosvrcb");
int stub_18(void) { return 0; }
int stub_19(void) __asm__("Java_com_tencent_tp_TssSdk_setuserinfo");
int stub_19(void) { return 0; }
int stub_20(void) __asm__("Java_com_tencent_tp_TssSdk_setuserinfoex");
int stub_20(void) { return 0; }
int stub_21(void) __asm__("Java_com_tss_gamedemo_Game_init");
int stub_21(void) { return 0; }
int stub_22(void) __asm__("Java_com_tss_gamedemo_Game_onPause");
int stub_22(void) { return 0; }
int stub_23(void) __asm__("Java_com_tss_gamedemo_Game_onResume");
int stub_23(void) { return 0; }
int stub_24(void) __asm__("TssJavaMethod_SendCmd");
int stub_24(void) { return 0; }
int stub_25(void) __asm__("TssSDKDelReportData");
int stub_25(void) { return 0; }
int stub_26(void) __asm__("TssSDKGetReportData");
int stub_26(void) { return 0; }
int stub_27(void) __asm__("TssSDKInit");
int stub_27(void) { return 0; }
int stub_28(void) __asm__("TssSDKOnPause");
int stub_28(void) { return 0; }
int stub_29(void) __asm__("TssSDKOnRecvData");
int stub_29(void) { return 0; }
int stub_30(void) __asm__("TssSDKOnResume");
int stub_30(void) { return 0; }
int stub_31(void) __asm__("TssSDKSetUserInfo");
int stub_31(void) { return 0; }
int stub_32(void) __asm__("_ZN3tp210gen_randomEv");
int stub_32(void) { return 0; }
int stub_33(void) __asm__("_ZN6TssSdk10gen_randomEv");
int stub_33(void) { return 0; }
int stub_34(void) __asm__("_ZN6TssSdk16sdt_report_errorEv");
int stub_34(void) { return 0; }
int stub_35(void) __asm__("tp2_dec_tss_info");
int stub_35(void) { return 0; }
int stub_36(void) __asm__("tp2_free_anti_data");
int stub_36(void) { return 0; }
int stub_37(void) __asm__("tp2_getver");
int stub_37(void) { return 0; }
int stub_38(void) __asm__("tp2_regist_tss_info_receiver");
int stub_38(void) { return 0; }
int stub_39(void) __asm__("tp2_sdk_init");
int stub_39(void) { return 0; }
int stub_40(void) __asm__("tp2_sdk_init_ex");
int stub_40(void) { return 0; }
int stub_41(void) __asm__("tp2_sdk_ioctl");
int stub_41(void) { return 0; }
int stub_42(void) __asm__("tp2_setgamestatus");
int stub_42(void) { return 0; }
int stub_43(void) __asm__("tp2_setoptions");
int stub_43(void) { return 0; }
int stub_44(void) __asm__("tp2_setuserinfo");
int stub_44(void) { return 0; }
int stub_45(void) __asm__("tss_del_report_data");
int stub_45(void) { return 0; }
int stub_46(void) __asm__("tss_enable_get_report_data");
int stub_46(void) { return 0; }
int stub_47(void) __asm__("tss_get_report_data");
int stub_47(void) { return 0; }
int stub_48(void) __asm__("tss_get_report_data2");
int stub_48(void) { return 0; }
int stub_49(void) __asm__("tss_jni_cmd");
int stub_49(void) { return 0; }
int stub_50(void) __asm__("tss_log_str");
int stub_50(void) { return 0; }
int stub_51(void) __asm__("tss_sdk_dec_tss_info");
int stub_51(void) { return 0; }
int stub_52(void) __asm__("tss_sdk_decryptpacket");
int stub_52(void) { return 0; }
int stub_53(void) __asm__("tss_sdk_encryptpacket");
int stub_53(void) { return 0; }
int stub_54(void) __asm__("tss_sdk_gen_session_data");
int stub_54(void) { return 0; }
int stub_55(void) __asm__("tss_sdk_init");
int stub_55(void) { return 0; }
int stub_56(void) __asm__("tss_sdk_ioctl");
int stub_56(void) { return 0; }
int stub_57(void) __asm__("tss_sdk_ischeatpacket");
int stub_57(void) { return 0; }
int stub_58(void) __asm__("tss_sdk_rcv_anti_data");
int stub_58(void) { return 0; }
int stub_59(void) __asm__("tss_sdk_regist_tss_info_receiver");
int stub_59(void) { return 0; }
int stub_60(void) __asm__("tss_sdk_set_token");
int stub_60(void) { return 0; }
int stub_61(void) __asm__("tss_sdk_setgamestatus");
int stub_61(void) { return 0; }
int stub_62(void) __asm__("tss_sdk_setuserinfo");
int stub_62(void) { return 0; }
int stub_63(void) __asm__("tss_sdk_setuserinfo_ex");
int stub_63(void) { return 0; }
int stub_64(void) __asm__("tss_sdk_wait_verify");
int stub_64(void) { return 0; }
int stub_65(void) __asm__("tss_sdt_double2uint64");
int stub_65(void) { return 0; }
int stub_66(void) __asm__("tss_sdt_float2uint");
int stub_66(void) { return 0; }
int stub_67(void) __asm__("tss_sdt_uint2float");
int stub_67(void) { return 0; }
int stub_68(void) __asm__("tss_sdt_uint642double");
int stub_68(void) { return 0; }
int stub_69(void) __asm__("tss_unity_is_enable");
int stub_69(void) { return 0; }
int stub_70(void) __asm__("tss_unity_str");
int stub_70(void) { return 0; }
