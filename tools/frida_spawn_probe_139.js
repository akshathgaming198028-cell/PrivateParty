/*
 * 1.39 waiting-room/player-spawn probe.
 *
 * Hooks resolved IL2CPP method starts and records only call order, elapsed time,
 * thread ID, object pointers and the explicit waiting-room boolean. It does not
 * read object memory, account IDs, names, tokens, or packet buffers.
 *
 * Target: the existing 32-bit Barbosa 1.39 client on a device you control.
 */
'use strict';

const MODULE_NAME = 'libil2cpp.so';
const startedAt = Date.now();
const counts = Object.create(null);
let installed = false;
let connectHookInstalled = false;
let syncStateCalls = 0;
let kinematicsCalls = 0;
let uiUpdateCalls = 0;
let loadingCalls = 0;
let unserializeCalls = 0;
let bossHpReadCalls = 0;
let bossHpChangeCalls = 0;
let playerCreateCalls = 0;
let playerCreateNonNullReturns = 0;
let playerCreateNullReturns = 0;
let spawnVerdictScheduled = false;
let playerNetworkCtorCalls = 0;
let initPropertiesCalls = 0;
let waitingRoomStateCalls = 0;
let kinematicsUpdateCalls = 0;
let playerCameraFieldState = 'unknown';
let lastPlayerObject = ptr(0);
let followCameraGetterCalls = 0;
let cameraControllerGetterCalls = 0;
let cameraControllerSetterCalls = 0;
let localPlayerCheckCalls = 0;
let localPlayerTrueChecks = 0;
let localPlayerFalseChecks = 0;
let staticLocalPlayerCheckCalls = 0;
let staticLocalPlayerTrueChecks = 0;
let staticLocalPlayerFalseChecks = 0;
let localPlayerAccessorCalls = 0;
let localPlayerAccessorNonNullCalls = 0;
let localPlayerAccessorPointer = null;
let localPlayerAccessorMatchesFactory = false;
let localPlayerStatusByObject = Object.create(null);
let createdPlayerLocalStatusByPointer = Object.create(null);
let createLocalCheckByThread = Object.create(null);
let followCameraPointerByPlayer = Object.create(null);
let cameraByController = Object.create(null);
let playerCreateFlagTrueCalls = 0;
let playerCreateFlagFalseCalls = 0;
let playerSetupCmdDepth = 0;
let playerSetupRpcDepth = 0;
let playerNetworkCtorInsideCreateCalls = 0;
const activeCreateDepth = Object.create(null);
let createdPlayerObjects = Object.create(null);
let followCameraGetterNonNullByPlayer = Object.create(null);
let lastGachaPurchaseAt = 0;
let lastLoadoutChangeAt = 0;
let lastMapOpeningRequestAt = 0;
let lastProfileRequestAt = 0;
let lastMapOpeningUpdateAt = 0;
const protoTypeNameByPointer = Object.create(null);
const interestingProtoMemberNames = {
    nickname: true, avatar_id: true, unlocked_level: true, skin_color: true,
    clothes: true, equiped_skills: true, is_selected: true, pve_primary_weapon: true,
    id: true, level: true, exp: true, skin_id: true, actions: true, skills: true,
    chest_id: true, lottery_count_weekly: true, exchanged_reward_list: true,
    next_free_time: true, not_got_num: true, limit_purchase_count_one: true,
    limit_purchase_count_ten: true, first_draw_reward_num: true,
    lottery_goods: true, reward_goods: true, extra_one_goods: true,
    has_big_reward: true, item_id: true, is_show: true, repeated_item_id: true,
    repeated_item_num: true, item_type: true, item_num: true, reward_level: true,
    turntable_props_type: true, drop_up_ratio: true, account_id: true,
    success: true, reason: true, profile_res: true, skill_res: true, pet_info: true,
    wallet: true, selected_items: true, items: true, item_list: true,
    extra_rewards: true, chest_type: true, type: true, forge_tab_id: true,
    priority: true, coin_type: true, exchange_itemid: true, free_type: true,
    chest_activity: true, chest_model_id: true, once_price: true, ten_price: true,
    origin_award_type: true, origin_award_id: true, origin_award_num: true,
    dest_award_type: true, dest_award_id: true, dest_award_num: true,
    map_id: true, game_mode: true, match_mode: true, enable: true,
    pve_force_mm: true, sort_id: true, mode_id: true, language: true,
    translation: true, opening_info_list: true, timezone_offset_secs: true,
    game_mode_name_list: true, limited_rank: true, limited_count: true,
    is_new: true, config_start_time: true, config_end_time: true,
    player_count_limit: true, level_visual_style: true, difficulty: true,
    weekday: true, map_mode: true, config_id: true, info_id: true,
    is_permanent: true, force_autoMatch: true, start_time: true, end_time: true,
    draw_type: true, consume_type: true, repurchase: true, is_repurchase: true,
    chest_sub_id: true, gacha_type: true, count: true, condition_num: true,
    is_login: true, loadouts: true, group_id: true, old_loadout: true,
    new_loadout: true, currency_type: true, slot_index: true
};

function emit(name, details) {
    counts[name] = (counts[name] || 0) + 1;
    const elapsed = Date.now() - startedAt;
    const suffix = details ? ' ' + details : '';
    console.log('[SPAWN139 +' + elapsed + 'ms tid=' + Process.getCurrentThreadId() +
        '] ' + name + ' #' + counts[name] + suffix);
}

function safeIl2CppString(value) {
    try {
        if (value.isNull()) return 'null';
        const length = value.add(0x08).readU32();
        if (length > 256) return 'len=' + length;
        const textValue = length ? value.add(0x0c).readUtf16String(length) : '';
        return /^[A-Za-z0-9_./-]{0,256}$/.test(textValue) ? textValue : 'len=' + length;
    } catch (e) {
        return 'unreadable';
    }
}

function safeListCount(value) {
    try {
        if (value.isNull()) return -1;
        const count = value.add(0x0c).readS32();
        return count >= 0 && count <= 10000 ? count : -1;
    } catch (e) {
        return -1;
    }
}

function safeReadU32(pointer, offset) {
    try { return pointer.add(offset).readU32(); } catch (e) { return -1; }
}
function safeReadPointer(pointer, offset) {
    try { return pointer.add(offset).readPointer(); } catch (e) { return ptr(0); }
}
function menuUmaStringLength(base) {
    try {
        // MenuScript.umaString is static field 0x00; type-info slot is
        // resolved from the 1.39 metadata-usage scan.
        const menuClass = methodAddress(base, 0x02DFBC04).readPointer();
        if (menuClass.isNull()) return -1;
        const staticFields = menuClass.add(0x50).readPointer();
        if (staticFields.isNull()) return -1;
        const umaString = staticFields.readPointer();
        if (umaString.isNull()) return 0;
        return safeReadU32(umaString, 0x08);
    } catch (e) {
        return -1;
    }
}

function safeReadU8(pointer, offset) {
    try { return pointer.add(offset).readU8(); } catch (e) { return -1; }
}

function summarizeGameModeSetting(pointer) {
    if (pointer.isNull()) return 'null';
    return 'player_hp=' + safeReadU32(pointer, 0x08) +
        ' vehicle_hp=' + safeReadU32(pointer, 0x0c) +
        ' inventory=' + safeReadU8(pointer, 0x11) +
        ' quit=' + safeReadU8(pointer, 0x17) +
        ' unlimited_ammo=' + safeReadU8(pointer, 0x27) +
        ' unlimited_bag=' + safeReadU8(pointer, 0x28) +
        ' big_head=' + safeReadU8(pointer, 0x2b) +
        ' score_to_win=' + safeReadU32(pointer, 0x2c);
}

function summarizeMapModeData(pointer) {
    if (pointer.isNull()) return 'null';
    return 'match=' + safeReadU32(pointer, 0x08) +
        ' game=' + safeReadU32(pointer, 0x0c) +
        ' map=' + safeReadU32(pointer, 0x10) +
        ' config=' + safeReadU32(pointer, 0x20) +
        ' sort=' + safeReadU32(pointer, 0x2c);
}

function summarizeMapOpeningInfo(pointer) {
    if (pointer.isNull()) return 'null';
    let config = 'null';
    try {
        const mapConfig = pointer.add(0x08).readPointer();
        if (!mapConfig.isNull()) {
            config = 'config=' + safeReadU32(mapConfig, 0x08) +
                ' map=' + safeReadU32(mapConfig, 0x0c) +
                ' mode=' + safeReadU32(mapConfig, 0x10);
        }
    } catch (e) {}
    return config +
        ' match=' + safeReadU32(pointer, 0x44) +
        ' info_id=' + safeReadU32(pointer, 0x48) +
        ' limited_rank=' + safeReadU32(pointer, 0x3c) +
        ' limited_count=' + safeReadU32(pointer, 0x40) +
        ' permanent=' + safeReadU8(pointer, 0x4d) +
        ' auto_match=' + safeReadU8(pointer, 0x4e) +
        ' sort=' + safeReadU32(pointer, 0x78);
}

function summarizeMapList(listPointer, kind) {
    try {
        if (listPointer.isNull()) {
            emit(kind, 'list_is_null=true');
            return;
        }
        const items = listPointer.add(0x08).readPointer();
        const count = listPointer.add(0x0c).readU32();
        const safeCount = Math.min(count, 32);
        emit(kind, 'count=' + count);
        if (items.isNull()) return;
        for (let i = 0; i < safeCount; i++) {
            const item = items.add(0x10 + i * Process.pointerSize).readPointer();
            if (kind === 'UIModelMapOpeningInfo.MapModeList') {
                emit(kind + '.item', 'index=' + i + ' ' + summarizeMapModeData(item));
            } else {
                emit(kind + '.item', 'index=' + i + ' ' + summarizeMapOpeningInfo(item));
            }
        }
    } catch (e) {
        emit(kind, 'read_error=' + e);
    }
}

function methodAddress(base, offset) {
    // The exact 1.39 libil2cpp.so methods were decoded as ARM-state
    // instructions (not Thumb). Keep the metadata RVA 4-byte aligned.
    return base.add(offset);
}

function attach(base, name, offset, onEnter, onLeave) {
    try {
        const address = methodAddress(base, offset);
        Interceptor.attach(address, {
            onEnter(args) {
                if (onEnter) {
                    try { onEnter.call(this, args); }
                    catch (e) { emit(name + '.hook_error', String(e)); }
                } else {
                    emit(name, 'this=' + args[0]);
                }
            },
            onLeave(retval) {
                if (onLeave) {
                    try { onLeave.call(this, retval); }
                    catch (e) { emit(name + '.return_hook_error', String(e)); }
                }
            }
        });
        console.log('[SPAWN139] hooked ' + name + ' @ ' + address);
    } catch (e) {
        console.log('[SPAWN139] FAILED ' + name + ': ' + e);
    }
}

function hookRelevantConnects() {
    if (connectHookInstalled) return;
    const address = Module.findExportByName('libc.so', 'connect');
    if (!address) {
        console.log('[SPAWN139] libc connect export not found');
        return;
    }
    const trackedPorts = {
        80: true, 443: true, 6674: true, 8012: true,
        8006: true, 11006: true, 12006: true, 13006: true,
        10006: true, 10701: true, 10702: true, 10112: true,
        8088: true, 18080: true, 8008: true, 8020: true,
        11008: true, 11020: true, 12008: true, 12020: true,
        13008: true, 13020: true
    };
    Interceptor.attach(address, {
        onEnter(args) {
            try {
                const sockaddr = args[1];
                if (sockaddr.isNull()) return;
                const family = sockaddr.readU16();
                if (family !== 2 && family !== 10) return;
                const rawPort = sockaddr.add(2).readU16();
                const port = ((rawPort & 0xff) << 8) | (rawPort >>> 8);
                if (!trackedPorts[port]) return;
                let scope = family === 10 ? 'ipv6' : 'public';
                if (family === 2) {
                    const rawIp = sockaddr.add(4).readU32();
                    const a = rawIp & 0xff;
                    const b = (rawIp >>> 8) & 0xff;
                    if (a === 127) scope = 'loopback';
                    else if (a === 10 || (a === 172 && b >= 16 && b <= 31) ||
                             (a === 192 && b === 168)) scope = 'private';
                }
                emit('socket.connect', 'family=' + family + ' port=' + port + ' scope=' + scope);
            } catch (e) {}
        }
    });
    connectHookInstalled = true;
    console.log('[SPAWN139] hooked libc connect @ ' + address);
}

function install() {
    if (installed) return true;
    const mod = Process.findModuleByName(MODULE_NAME);
    if (!mod) return false;
    installed = true;
    hookRelevantConnects();
    console.log('[SPAWN139] module=' + MODULE_NAME +
        ' base=' + mod.base + ' arch=' + Process.arch);

    // Game UDP dispatcher registration: map captured command IDs to generic message types.
    const trackedUdpCommands = {
        2: true, 3: true, 100: true, 101: true, 102: true, 103: true,
        104: true, 105: true, 106: true, 107: true, 108: true, 110: true,
        111: true, 112: true, 114: true, 115: true, 116: true, 117: true,
        118: true, 121: true, 124: true, 125: true, 128: true, 129: true,
        130: true, 133: true, 134: true, 135: true, 136: true, 137: true,
        138: true, 139: true, 140: true, 141: true, 142: true, 143: true,
        144: true, 146: true, 148: true, 150: true, 152: true, 155: true,
        156: true, 157: true, 158: true, 162: true, 163: true, 164: true,
        165: true, 168: true, 170: true, 180: true, 189: true, 192: true,
        195: true, 198: true, 207: true, 212: true, 215: true, 219: true,
        220: true, 221: true, 222: true, 227: true, 232: true, 234: true,
        237: true, 241: true, 246: true, 247: true, 278: true, 327: true,
        417: true, 419: true, 420: true, 422: true, 424: true, 431: true,
        432: true, 435: true, 448: true, 449: true, 455: true, 456: true,
        457: true, 500: true, 501: true, 533: true, 583: true, 658: true,
        1000: true, 1001: true, 1002: true, 1003: true, 1005: true,
        1009: true, 1010: true, 1011: true
    };
    attach(mod.base, 'NetworkClient_1.RegisterHandler', 0x01BACCA8,
        function(args) {
            const command = args[1].toUInt32();
            if (trackedUdpCommands[command]) {
                emit('NetworkClient_1.RegisterHandler',
                    'cmd=' + command +
                    ' handler=' + args[2] +
                    ' methodInfo=' + args[3]);
            }
        });

    attach(mod.base, 'NetworkMessageDispatcher.GetCmdType', 0x021FA254,
        function(args) {
            this.command = args[1].toUInt32();
        }, function(retval) {
            if (trackedUdpCommands[this.command]) {
                emit('NetworkMessageDispatcher.GetCmdType',
                    'cmd=' + this.command + ' type=' + retval);
            }
        });
    attach(mod.base, 'NetworkMessageDispatcher.Invoke', 0x021FA324,
        function(args) {
            const command = args[1].toUInt32();
            if (trackedUdpCommands[command]) {
                emit('NetworkMessageDispatcher.Invoke',
                    'cmd=' + command + ' message=' + args[2]);
            }
        });

    attach(mod.base, 'NetworkMessageDispatcher.RegisterHandler', 0x01BACD10,
        function(args) {
            const command = args[1].toUInt32();
            if (trackedUdpCommands[command]) {
                emit('NetworkMessageDispatcher.RegisterHandler',
                    'cmd=' + command +
                    ' handler=' + args[2] +
                    ' methodInfo=' + args[3]);
            }
        });
    attach(mod.base, 'RobotClient_GameBase.Start', 0x02401354,
        function(args) {
            emit('RobotClient.GameBase.Start', 'this=' + args[0]);
        });
    attach(mod.base, 'RobotClient_GameBase.Send', 0x02401E60,
        function(args) {
            emit('RobotClient.GameBase.Send',
                'cmd=' + args[1].toUInt32() +
                ' message=' + args[2] +
                ' flags=' + args[3].toUInt32());
        });
    attach(mod.base, 'RobotClient_GameBase.OnConnected', 0x024020E4,
        function(args) {
            emit('RobotClient.GameBase.OnConnected', 'this=' + args[0]);
        });
    attach(mod.base, 'RobotClient_GameBase.OnDisconnected', 0x024020E8,
        function(args) {
            emit('RobotClient.GameBase.OnDisconnected', 'this=' + args[0]);
        });
    // 1.39's game-specific RUDP message handlers (separate from Unity UNet IDs).
    attach(mod.base, 'RobotClient_GameBase.OnMsgJoinMatchRes', 0x02402158,
        function(args) {
            emit('RobotClient.OnMsgJoinMatchRes', 'message=' + args[1]);
        });
    attach(mod.base, 'RobotClient_GameBase.OnMsgPlayerJoin', 0x0240234C,
        function(args) {
            emit('RobotClient.OnMsgPlayerJoin', 'message=' + args[1]);
        });
    attach(mod.base, 'RobotClient_GameBase.OnMsgPlayerDead', 0x0240259C,
        function(args) {
            emit('RobotClient.OnMsgPlayerDead', 'message=' + args[1]);
        });
    attach(mod.base, 'RobotClient_GameBase.OnMsgBattleStart', 0x024026B0,
        function(args) {
            emit('RobotClient.OnMsgBattleStart', 'message=' + args[1]);
        });
    attach(mod.base, 'RobotClient_GameBase.OnMsgMatchEnd', 0x024027F8,
        function(args) {
            emit('RobotClient.OnMsgMatchEnd', 'message=' + args[1]);
        });
    // Unity UNet system-message registration is separate from the game's UDP dispatcher.
    attach(mod.base, 'NetworkClient.RegisterHandler', 0x00EFE398,
        function(args) {
            emit('Unity.NetworkClient.RegisterHandler',
                'msg_type=' + args[1].toInt32() +
                ' handler=' + args[2] +
                ' methodInfo=' + args[3]);
        });
    attach(mod.base, 'NetworkClient.RegisterHandlerSafe', 0x00EE13D4,
        function(args) {
            emit('Unity.NetworkClient.RegisterHandlerSafe',
                'msg_type=' + args[1].toInt32() +
                ' handler=' + args[2] +
                ' methodInfo=' + args[3]);
        });
    attach(mod.base, 'NetworkClient_1.RegisterHandler', 0x01BACCA8,
        function(args) {
            emit('NetworkClient_1.RegisterHandler',
                'msg_type=' + args[1].toInt32() +
                ' handler=' + args[2] +
                ' methodInfo=' + args[3]);
        });
    attach(mod.base, 'ClientScene.RegisterSystemHandlers', 0x00EE00B0,
        function(args) {
            emit('ClientScene.RegisterSystemHandlers',
                'client=' + args[1] + ' local_client=' + args[2].toInt32());
        });
    attach(mod.base, 'NetworkMessageDispatcher.GetCmdType', 0x021FA254,
        function(args) {
            this.command = args[1].toUInt32();
        }, function(retval) {
            if (trackedUdpCommands[this.command]) {
                emit('NetworkMessageDispatcher.GetCmdType',
                    'cmd=' + this.command + ' type=' + retval);
            }
        });
    attach(mod.base, 'NetworkMessageDispatcher.Invoke', 0x021FA324,
        function(args) {
            const command = args[1].toUInt32();
            if (trackedUdpCommands[command]) {
                emit('NetworkMessageDispatcher.Invoke',
                    'cmd=' + command + ' message=' + args[2]);
            }
        });
    attach(mod.base, 'NetworkClient.Send', 0x00EFC980,
        function(args) {
            const now = Date.now();
            const sinceGacha = lastGachaPurchaseAt ? now - lastGachaPurchaseAt : -1;
            const sinceLoadout = lastLoadoutChangeAt ? now - lastLoadoutChangeAt : -1;
            const sinceMapOpening = lastMapOpeningRequestAt ? now - lastMapOpeningRequestAt : -1;
            if ((sinceGacha >= 0 && sinceGacha < 2000) ||
                (sinceLoadout >= 0 && sinceLoadout < 2000) ||
                (sinceMapOpening >= 0 && sinceMapOpening < 2000)) {
                emit('NetworkClient.Send.feature_request',
                    'msg_type=' + args[1].toInt32() +
                    ' since_gacha_ms=' + sinceGacha +
                    ' since_loadout_ms=' + sinceLoadout +
                    ' since_map_opening_ms=' + sinceMapOpening);
            }
        });

    // MessageNotify fields used by the periodic cmd=8 matchmaking handler.
    attach(mod.base, 'MessageNotify.get_protocol', 0x024E77BC,
        function(args) {}, function(retval) {
            emit('MessageNotify.get_protocol', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'MessageNotify.get_ret', 0x024E77CC,
        function(args) {}, function(retval) {
            emit('MessageNotify.get_ret', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'MessageNotify.get_cmd', 0x024E77DC,
        function(args) {}, function(retval) {
            emit('MessageNotify.get_cmd', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'MessageNotify.get_content', 0x024E77EC,
        function(args) {}, function(retval) {
            try {
                if (retval.isNull()) {
                    emit('MessageNotify.get_content', 'null');
                    return;
                }
                const length = retval.add(0x0c).readU32();
                const count = Math.min(length, 8);
                const bytes = count ? new Uint8Array(retval.add(0x10).readByteArray(count)) : [];
                const prefix = Array.from(bytes).map(x => x.toString(16).padStart(2, '0')).join('');
                emit('MessageNotify.get_content',
                    'length=' + length + ' prefix=' + prefix);
            } catch (e) {
                emit('MessageNotify.get_content', 'read failed: ' + e);
            }
        });

    // Periodic matchmaking status message handler (server cmd=8).
    attach(mod.base, 'LobbyServiceConnectionHandler.OnMsgMatchMaking',
        0x01CF7B68, function(args) {
            emit('OnMsgMatchMaking.status', 'message_ptr=' + args[1]);
        });

    attach(mod.base, 'LobbyServiceConnectionHandler.OnMsgMatchMaking.callback',
        0x01CFBF58);

    // Matchmaking UI lifecycle: selection, waiting screen, and end transition.
    attach(mod.base, 'UIModelMatch.RequestStartMatchMaking', 0x00F84684,
        function(args) {
            emit('UIModelMatch.RequestStartMatchMaking',
                'map=' + args[1].toInt32() +
                ' game=' + args[2].toInt32() +
                ' match=' + args[3].toInt32() +
                ' difficulty=' + args[4].toInt32());
        });
    attach(mod.base, 'UIModelMatch.RequestCancelMatchMaking', 0x00F84CE8);
    attach(mod.base, 'UIFrontEndScene.OnStartMatchMaking', 0x00BEFC48);
    attach(mod.base, 'UIFrontEndScene.OnEndMatchMaking', 0x00BF0430);
    attach(mod.base, 'UIMatchMakingWatingController.OnUIInit', 0x014F8A68);
    attach(mod.base, 'UIMatchMakingWatingController.Update', 0x014F8C68,
        function(args) {
            uiUpdateCalls++;
            if (uiUpdateCalls === 1 || uiUpdateCalls % 60 === 0)
                emit('UIMatchMakingWatingController.Update', 'calls=' + uiUpdateCalls);
        });
    attach(mod.base, 'UIMatchMakingWatingController.OnBtnCancel', 0x014F8E30);
    attach(mod.base, 'UIFrontEndScene.IsMatchMakingLoading', 0x00BF21E4,
        function(args) {
            loadingCalls++;
        }, function(retval) {
            if (loadingCalls === 1 || loadingCalls % 60 === 0)
                emit('UIFrontEndScene.IsMatchMakingLoading',
                    'calls=' + loadingCalls + ' value=' + retval.toInt32());
        });

    // Match-found notification handler and decoded protobuf accessors.
    attach(mod.base, 'LobbyServiceConnectionHandler.OnMsgMatchMakingSussNtf',
        0x01CF86EC, function(args) {
            emit('OnMsgMatchMakingSussNtf',
                'ret=' + args[1].toInt32() + ' data=' + args[2]);
            if (!spawnVerdictScheduled) {
                spawnVerdictScheduled = true;
                // Exclude any player construction from the pre-match lobby.
                playerCreateCalls = 0;
                playerCreateNonNullReturns = 0;
                playerCreateNullReturns = 0;
                playerCreateFlagTrueCalls = 0;
                playerCreateFlagFalseCalls = 0;
                playerNetworkCtorInsideCreateCalls = 0;
                followCameraGetterCalls = 0;
                cameraControllerGetterCalls = 0;
                cameraControllerSetterCalls = 0;
                localPlayerCheckCalls = 0;
                localPlayerTrueChecks = 0;
                localPlayerFalseChecks = 0;
                staticLocalPlayerCheckCalls = 0;
                staticLocalPlayerTrueChecks = 0;
                staticLocalPlayerFalseChecks = 0;
                localPlayerAccessorCalls = 0;
                localPlayerAccessorNonNullCalls = 0;
                localPlayerAccessorPointer = null;
                localPlayerAccessorMatchesFactory = false;
                localPlayerStatusByObject = Object.create(null);
                createdPlayerLocalStatusByPointer = Object.create(null);
                createLocalCheckByThread = Object.create(null);
                followCameraPointerByPlayer = Object.create(null);
                cameraByController = Object.create(null);
                Object.keys(activeCreateDepth).forEach(function(key) {
                    delete activeCreateDepth[key];
                });
                createdPlayerObjects = Object.create(null);
                followCameraGetterNonNullByPlayer = Object.create(null);
                playerNetworkCtorCalls = 0;
                initPropertiesCalls = 0;
                waitingRoomStateCalls = 0;
                kinematicsUpdateCalls = 0;
                playerCameraFieldState = 'unknown';
                lastPlayerObject = ptr(0);
                emit('WAITING_ISLAND_SPAWN_WINDOW',
                    'opened_after_match_found duration_ms=50000');
                setTimeout(function() {
                    if (!lastPlayerObject.isNull()) {
                        try {
                            const mainCamera = lastPlayerObject.add(0x30).readPointer();
                            const characterController = lastPlayerObject.add(0x68).readPointer();
                            const followCamera = lastPlayerObject.add(0xD8).readPointer();
                            playerCameraFieldState =
                                'main_camera_null=' + mainCamera.isNull() +
                                ',character_controller_null=' + characterController.isNull() +
                                ',follow_camera_null=' + followCamera.isNull();
                        } catch (e) {
                            playerCameraFieldState = 'read_error_at_verdict';
                        }
                    }
                    let mainCameraObjects = 0;
                    let characterControllerObjects = 0;
                    let followCameraFieldObjects = 0;
                    let followCameraGetterObjects = 0;
                    let followCameraWithCameraObjects = 0;
                    let localPlayerObjects = 0;
                    let remotePlayerObjects = 0;
                    let localityUnknownObjects = 0;
                    let localPlayerCameraReadyObjects = 0;
                    Object.keys(createdPlayerObjects).forEach(function(key) {
                        try {
                            const player = createdPlayerObjects[key];
                            if (!player.add(0x30).readPointer().isNull()) mainCameraObjects++;
                            if (!player.add(0x68).readPointer().isNull()) characterControllerObjects++;
                            if (!player.add(0xD8).readPointer().isNull()) followCameraFieldObjects++;
                            if (followCameraGetterNonNullByPlayer[key]) followCameraGetterObjects++;
                            const followCameraPointer = followCameraPointerByPlayer[key];
                            if (followCameraPointer && cameraByController[followCameraPointer]) {
                                followCameraWithCameraObjects++;
                            }
                            let isLocal = createdPlayerLocalStatusByPointer[key];
                            if (isLocal === undefined &&
                                    Object.prototype.hasOwnProperty.call(localPlayerStatusByObject, key)) {
                                isLocal = localPlayerStatusByObject[key];
                            }
                            if (isLocal === true) {
                                localPlayerObjects++;
                                if (followCameraPointer && cameraByController[followCameraPointer]) {
                                    localPlayerCameraReadyObjects++;
                                }
                            } else if (isLocal === false) {
                                remotePlayerObjects++;
                            } else {
                                localityUnknownObjects++;
                            }
                        } catch (e) {}
                    });
                    const localAccessorMatchesFactoryAtVerdict = !!localPlayerAccessorPointer &&
                        Object.prototype.hasOwnProperty.call(
                            createdPlayerObjects, localPlayerAccessorPointer
                        );
                    if (localAccessorMatchesFactoryAtVerdict) {
                        localPlayerObjects = Math.max(localPlayerObjects, 1);
                        const localFollowCamera = followCameraPointerByPlayer[localPlayerAccessorPointer];
                        if (localFollowCamera && cameraByController[localFollowCamera]) {
                            localPlayerCameraReadyObjects = Math.max(localPlayerCameraReadyObjects, 1);
                        }
                    }
                    let result = 'NO_CREATE_CALL';
                    if (playerCreateCalls > 0 && playerCreateNonNullReturns === 0) {
                        result = 'ONLY_NULL_RETURNS';
                    } else if (localAccessorMatchesFactoryAtVerdict || localPlayerObjects > 0) {
                        result = 'LOCAL_PLAYER_CREATED';
                    } else if (playerCreateNonNullReturns > 0 &&
                            remotePlayerObjects === Object.keys(createdPlayerObjects).length) {
                        result = 'ONLY_REMOTE_PLAYERS_CREATED';
                    } else if (localPlayerAccessorNonNullCalls > 0 &&
                            !localPlayerAccessorMatchesFactory) {
                        result = 'LOCAL_PLAYER_PRESENT_UNTRACKED';
                    } else if (playerCreateNonNullReturns > 0) {
                        result = 'PLAYER_OBJECTS_RETURNED_LOCALITY_UNKNOWN';
                    }
                    emit('WAITING_ISLAND_PLAYER_CREATE_VERDICT',
                        'result=' + result +
                        ' calls=' + playerCreateCalls +
                        ' nonnull_returns=' + playerCreateNonNullReturns +
                        ' null_returns=' + playerCreateNullReturns +
                        ' flag_true=' + playerCreateFlagTrueCalls +
                        ' flag_false=' + playerCreateFlagFalseCalls +
                        ' network_ctor_inside_create=' + playerNetworkCtorInsideCreateCalls +
                        ' network_ctor=' + playerNetworkCtorCalls +
                        ' init_properties=' + initPropertiesCalls +
                        ' waiting_room_state=' + waitingRoomStateCalls +
                        ' kinematics_updates=' + kinematicsUpdateCalls +
                        ' camera_fields=' + playerCameraFieldState +
                        ' player_objects=' + Object.keys(createdPlayerObjects).length +
                        ' main_camera_objects=' + mainCameraObjects +
                        ' character_controller_objects=' + characterControllerObjects +
                        ' follow_camera_field_objects=' + followCameraFieldObjects +
                        ' follow_camera_getter_objects=' + followCameraGetterObjects +
                        ' follow_camera_with_camera_objects=' + followCameraWithCameraObjects +
                        ' local_player_objects=' + localPlayerObjects +
                        ' remote_player_objects=' + remotePlayerObjects +
                        ' locality_unknown_objects=' + localityUnknownObjects +
                        ' local_player_camera_ready_objects=' + localPlayerCameraReadyObjects +
                        ' local_check_calls=' + localPlayerCheckCalls +
                        ' local_check_true=' + localPlayerTrueChecks +
                        ' local_check_false=' + localPlayerFalseChecks +
                        ' static_local_check_calls=' + staticLocalPlayerCheckCalls +
                        ' static_local_check_true=' + staticLocalPlayerTrueChecks +
                        ' static_local_check_false=' + staticLocalPlayerFalseChecks +
                        ' local_accessor_calls=' + localPlayerAccessorCalls +
                        ' local_accessor_nonnull=' + localPlayerAccessorNonNullCalls +
                        ' local_accessor_matches_factory=' + localAccessorMatchesFactoryAtVerdict +
                        ' follow_camera_getter_calls=' + followCameraGetterCalls +
                        ' camera_controller_getter_calls=' + cameraControllerGetterCalls +
                        ' camera_controller_setter_calls=' + cameraControllerSetterCalls +
                        ' observation_ms=50000');
                }, 50000);
            }
        });
    attach(mod.base, 'LobbyServiceConnectionHandler.OnMsgMatchMakingStartNtf',
        0x01CF8FCC, function(args) {
            emit('OnMsgMatchMakingStartNtf', 'ret=' + args[1].toInt32());
        });
    attach(mod.base, 'MatchmakingSussNtf.ctor', 0x0232BA0C);

    // Scalar getters are safe to record; string getters log pointers only.
    const scalarGetters = [
        ['MatchmakingSussNtf.get_sleep_ms', 0x0232BB48],
        ['MatchmakingSussNtf.get_map_id', 0x0232BB58],
        ['MatchmakingSussNtf.get_game_mode', 0x0232BB68],
        ['MatchmakingSussNtf.get_match_mode', 0x0232BB78],
        ['MatchmakingSussNtf.get_use_cache', 0x0232BB88],
        ['MatchmakingSussNtf.get_level_visual_style', 0x0232BB98],
        ['MatchmakingSussNtf.get_difficulty', 0x0232BBA8],
        ['MatchmakingSussNtf.get_first_login', 0x0232BBB8]
    ];
    scalarGetters.forEach(function(item) {
        attach(mod.base, item[0], item[1], null, function(retval) {
            emit(item[0], 'value=' + retval.toInt32());
        });
    });
    [
        ['MatchmakingSussNtf.get_server_addr', 0x0232BB30],
        ['MatchmakingSussNtf.get_secret', 0x0232BB38],
        ['MatchmakingSussNtf.get_prepare_token', 0x0232BB40]
    ].forEach(function(item) {
        attach(mod.base, item[0], item[1], null, function(retval) {
            emit(item[0], 'string_ptr=' + retval);
        });
    });

    // Waiting-room response bookkeeping.
    attach(mod.base, 'WaitingResponseHandler.ctor', 0x01D875E4);
    attach(mod.base, 'WaitingResponseHandler.Init', 0x01D87690);

    // Distinguish modes that skip the waiting-room scene from PvP modes.
    attach(mod.base, 'GameFacade.IsNoWaitingRoomGame', 0x015FA2B0,
        null, function(retval) {
            emit('GameFacade.IsNoWaitingRoomGame', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'MapConfigData.MakeConfigID', 0x01D060B0,
        function(args) {
            emit('MapConfigData.MakeConfigID',
                'map_id=' + args[1].toUInt32() +
                ' mode_id=' + args[2].toUInt32());
        }, function(retval) {
            emit('MapConfigData.MakeConfigID.result',
                'config_id=' + retval.toUInt32());
        });
    attach(mod.base, 'MapConfigData.GetMapIDFromConfigID', 0x01D060BC,
        function(args) {
            emit('MapConfigData.GetMapIDFromConfigID',
                'config_id=' + args[1].toUInt32());
        }, function(retval) {
            emit('MapConfigData.GetMapIDFromConfigID.result',
                'map_id=' + retval.toUInt32());
        });
    attach(mod.base, 'MapConfigData.GetModeIDFromConfigID', 0x01D060D0,
        function(args) {
            emit('MapConfigData.GetModeIDFromConfigID',
                'config_id=' + args[1].toUInt32());
        }, function(retval) {
            emit('MapConfigData.GetModeIDFromConfigID.result',
                'mode_id=' + retval.toUInt32());
        });
    attach(mod.base, 'GameOpeningInfoDesc.get_map_id', 0x024C7E6C,
        null, function(retval) {
            if (lastMapOpeningUpdateAt && Date.now() - lastMapOpeningUpdateAt < 5000)
                emit('GameOpeningInfoDesc.get_map_id', 'value=' + retval.toUInt32());
        });
    attach(mod.base, 'GameOpeningInfoDesc.get_enable', 0x024C7EC4,
        null, function(retval) {
            if (lastMapOpeningUpdateAt && Date.now() - lastMapOpeningUpdateAt < 5000)
                emit('GameOpeningInfoDesc.get_enable', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'GameOpeningInfoDesc.get_game_mode', 0x024C7ED4,
        null, function(retval) {
            if (lastMapOpeningUpdateAt && Date.now() - lastMapOpeningUpdateAt < 5000)
                emit('GameOpeningInfoDesc.get_game_mode', 'value=' + retval.toUInt32());
        });
    attach(mod.base, 'GameOpeningInfoDesc.get_match_mode', 0x024C7EE4,
        null, function(retval) {
            if (lastMapOpeningUpdateAt && Date.now() - lastMapOpeningUpdateAt < 5000)
                emit('GameOpeningInfoDesc.get_match_mode', 'value=' + retval.toUInt32());
        });
    attach(mod.base, 'GameOpeningInfoDesc.get_pve_force_mm', 0x024C7F34,
        null, function(retval) {
            if (lastMapOpeningUpdateAt && Date.now() - lastMapOpeningUpdateAt < 5000)
                emit('GameOpeningInfoDesc.get_pve_force_mm', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'GameOpeningInfoDesc.get_sort_id', 0x024C7F4C,
        null, function(retval) {
            if (lastMapOpeningUpdateAt && Date.now() - lastMapOpeningUpdateAt < 5000)
                emit('GameOpeningInfoDesc.get_sort_id', 'value=' + retval.toUInt32());
        });
    attach(mod.base, 'GameModeSettingManager.GetModeSetting', 0x015FC360,
        function(args) {
            emit('GameModeSettingManager.GetModeSetting',
                'map=' + args[1].toInt32() +
                ' mode=' + args[2].toInt32() +
                ' is_waiting_room=' + args[3].toInt32());
        }, function(retval) {
            emit('GameModeSettingManager.GetModeSetting.return',
                'is_null=' + retval.isNull() + ' setting=' + retval);
        });

    // HTTP request routing: log only safe command/path text and type flags, never body or token values.
    attach(mod.base, 'HttpManager.RequestPost', 0x021F12AC,
        function(args) {
            emit('HttpManager.RequestPost',
                'cmd=' + safeIl2CppString(args[2]) +
                ' request_type=' + args[4].toInt32() +
                ' data_is_null=' + args[3].isNull());
        });
    // protobuf-net metadata: correlate property names with their actual wire tags.
    attach(mod.base, 'MonoType.get_FullName', 0x01A32E00,
        function(args) {
            this.typePointer = args[0].toString();
        }, function(retval) {
            if (!retval.isNull()) {
                protoTypeNameByPointer[this.typePointer] = safeIl2CppString(retval);
            }
        });
    attach(mod.base, 'ValueMember.SetName', 0x015242F8,
        function(args) {
            const name = safeIl2CppString(args[1]);
            if (!interestingProtoMemberNames[name]) return;
            let tag = -1;
            let parentType = 'unknown';
            try {
                tag = args[0].add(0x08).readS32();
                const typePointer = args[0].add(0x14).readPointer().toString();
                parentType = protoTypeNameByPointer[typePointer] || ('ptr=' + typePointer);
            } catch (e) {}
            emit('ProtoMember.field_tag',
                'type=' + parentType + ' property=' + name + ' tag=' + tag);
        });

    // Generic RequestPost<T> is a separate shared IL2CPP entry point.
    // It covers PlatformRegisterRes, MajorLoginRes, CSLotteryRes and other typed HTTP calls.
    attach(mod.base, 'HttpManager.RequestPost<T>', 0x01BACA40,
        function(args) {
            emit('HttpManager.RequestPost<T>',
                'cmd=' + safeIl2CppString(args[2]) +
                ' data_is_null=' + args[3].isNull() +
                ' request_type=' + args[7].toInt32() +
                ' response_type=' + args[8].toInt32());
        });
    attach(mod.base, 'HttpManager.CreatePostReq', 0x021F1390,
        function(args) {
            emit('HttpManager.CreatePostReq',
                'cmd=' + safeIl2CppString(args[2]) +
                ' request_type=' + args[4].toInt32() +
                ' response_type=' + args[5].toInt32());
        });

    // Offline login and model initialization state.
    attach(mod.base, 'UIModelUser.LoginOffline', 0x01579740,
        function(args) { emit('UIModelUser.LoginOffline', 'started'); });
    attach(mod.base, 'UIBaseModel.LoginOffline', 0x01A3F5D8,
        function(args) { emit('UIBaseModel.LoginOffline', 'started'); });
    attach(mod.base, 'UIModelManager.LoginOffline', 0x01A4B854,
        function(args) { emit('UIModelManager.LoginOffline', 'started'); });

    // Guest login stages and the separate protobuf LoginReq/LoginRes path.
    attach(mod.base, 'UIModelLogin.RequestServerStatus', 0x00F53BE4,
        function(args) {
            emit('UIModelLogin.RequestServerStatus',
                'region_is_null=' + args[1].isNull());
        });
    attach(mod.base, 'UIModelLogin.RequestRegionChoose', 0x00F563BC,
        function(args) {
            let regionLength = 'null';
            try {
                if (!args[1].isNull()) regionLength = args[1].add(0x08).readU32();
            } catch (e) {}
            emit('UIModelLogin.RequestRegionChoose',
                'region_length=' + regionLength);
        });
    attach(mod.base, 'UIModelLogin.RequestGetPlatformProfile', 0x00F56660,
        function(args) {
            emit('UIModelLogin.RequestGetPlatformProfile', 'started');
        });
    // Lobby mode availability and matchmaking selection; numeric mode IDs only.
    attach(mod.base, 'UILobbyNewController.IsSelectedSpeedMode', 0x00C53B3C,
        null, function(retval) {
            emit('UILobbyNewController.IsSelectedSpeedMode', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'UILobbyNewController.CheckMapMode', 0x00C52870,
        function(args) {
            emit('UILobbyNewController.CheckMapMode',
                'map_data_is_null=' + args[1].isNull() +
                ' show_tips=' + args[2].toInt32());
        }, function(retval) {
            emit('UILobbyNewController.CheckMapMode.result', 'available=' + retval.toInt32());
        });
    attach(mod.base, 'GameModeSettingManager.GetModeSetting', 0x015FC360,
        function(args) {
            emit('GameModeSettingManager.GetModeSetting',
                'map_id=' + args[1].toUInt32() +
                ' mode_id=' + args[2].toUInt32() +
                ' waiting_room=' + args[3].toInt32());
        }, function(retval) {
            emit('GameModeSettingManager.GetModeSetting.result',
                summarizeGameModeSetting(retval));
        });
    attach(mod.base, 'UIModelMapOpeningInfo.Login', 0x00F7A230,
        function(args) {
            emit('UIModelMapOpeningInfo.Login', 'called');
        });
    attach(mod.base, 'GameOpeningInfoReq.ctor', 0x025B30B8,
        function(args) {
            emit('GameOpeningInfoReq.ctor', 'created');
        });
    attach(mod.base, 'GameOpeningInfoReq.set_region', 0x025B319C,
        function(args) {
            let length = 'null';
            try { if (!args[1].isNull()) length = args[1].add(0x08).readU32(); } catch (e) {}
            emit('GameOpeningInfoReq.set_region', 'string_length=' + length);
        });
    attach(mod.base, 'GameOpeningInfoReq.set_language', 0x025B31A4,
        function(args) {
            let length = 'null';
            try { if (!args[1].isNull()) length = args[1].add(0x08).readU32(); } catch (e) {}
            emit('GameOpeningInfoReq.set_language', 'string_length=' + length);
        });
    attach(mod.base, 'LobbyServiceConnectionHandler.OnMsgGameOpeningInfoNtf', 0x01CF90C8,
        function(args) {
            let dataLength = -1;
            try { if (!args[2].isNull()) dataLength = args[2].add(0x0c).readU32(); } catch (e) {}
            emit('LobbyServiceConnectionHandler.OnMsgGameOpeningInfoNtf',
                'ret=' + args[1].toUInt32() + ' data_length=' + dataLength);
        });
    attach(mod.base, 'UIModelMapOpeningInfo.RequestMapOpeningInfo', 0x00F7A3D0,
        function(args) {
            lastMapOpeningRequestAt = Date.now();
            emit('UIModelMapOpeningInfo.RequestMapOpeningInfo', 'requested');
        });
    attach(mod.base, 'UIModelMapOpeningInfo.UpdateMapOpeningInfo', 0x00F7A620,
        function(args) {
            lastMapOpeningUpdateAt = Date.now();
            emit('UIModelMapOpeningInfo.UpdateMapOpeningInfo',
                'response_is_null=' + args[1].isNull());
        });
    attach(mod.base, 'UIModelMapOpeningInfo.IsMapOpening', 0x00F7B82C,
        function(args) {
            emit('UIModelMapOpeningInfo.IsMapOpening',
                'map_id=' + args[1].toUInt32() +
                ' game_mode=' + args[2].toUInt32() +
                ' match_mode=' + args[3].toUInt32());
        }, function(retval) {
            emit('UIModelMapOpeningInfo.IsMapOpening.result',
                'open=' + retval.toInt32());
        });
    attach(mod.base, 'UIModelMapOpeningInfo.GetMapModeData', 0x00F7CFC8,
        function(args) {
            emit('UIModelMapOpeningInfo.GetMapModeData',
                'match_mode=' + args[1].toUInt32() +
                ' game_mode=' + args[2].toUInt32() +
                ' map_mode=' + args[3].toUInt32());
        }, function(retval) {
            emit('UIModelMapOpeningInfo.GetMapModeData.result',
                summarizeMapModeData(retval));
        });
    attach(mod.base, 'UIModelMapOpeningInfo.GetOpeningInfo', 0x00F7CE88,
        function(args) {
            emit('UIModelMapOpeningInfo.GetOpeningInfo',
                'map_data=' + summarizeMapModeData(args[1]));
        }, function(retval) {
            emit('UIModelMapOpeningInfo.GetOpeningInfo.result',
                summarizeMapOpeningInfo(retval));
        });
    attach(mod.base, 'UIModelMapOpeningInfo.IsMapLimitedOpen', 0x00F7CCA8,
        function(args) {
            emit('UIModelMapOpeningInfo.IsMapLimitedOpen',
                'map_data_is_null=' + args[1].isNull());
        }, function(retval) {
            emit('UIModelMapOpeningInfo.IsMapLimitedOpen.result',
                'limited_open=' + retval.toInt32());
        });
    attach(mod.base, 'UIModelMapOpeningInfo.IsMapDataAvailable', 0x00F7DB2C,
        function(args) {
            emit('UIModelMapOpeningInfo.IsMapDataAvailable',
                'retry=' + args[1].toInt32());
        }, function(retval) {
            emit('UIModelMapOpeningInfo.IsMapDataAvailable.result',
                'available=' + retval.toInt32());
        });
    attach(mod.base, 'UIModelMapOpeningInfo.GetPVEMapModeDataByConfigID', 0x00F7D110,
        function(args) {
            emit('UIModelMapOpeningInfo.GetPVEMapModeDataByConfigID',
                'config_id=' + args[1].toUInt32());
        }, function(retval) {
            emit('UIModelMapOpeningInfo.GetPVEMapModeDataByConfigID.result',
                summarizeMapModeData(retval));
        });
    attach(mod.base, 'UIModelMapOpeningInfo.GetPVEMapDifficultyByConfigID', 0x00F7D474,
        function(args) {
            emit('UIModelMapOpeningInfo.GetPVEMapDifficultyByConfigID',
                'config_id=' + args[1].toUInt32());
        }, function(retval) {
            emit('UIModelMapOpeningInfo.GetPVEMapDifficultyByConfigID.result',
                'difficulty=' + retval.toInt32());
        });
    attach(mod.base, 'UIModelMapOpeningInfo.CanChangePVEMap', 0x00F7D858,
        null, function(retval) {
            emit('UIModelMapOpeningInfo.CanChangePVEMap',
                'allowed=' + retval.toInt32());
        });
    attach(mod.base, 'UIModelMapOpeningInfo.GetMapModeList', 0x00F7A004,
        null, function(retval) {
            summarizeMapList(retval, 'UIModelMapOpeningInfo.MapModeList');
        });
    attach(mod.base, 'UIModelMapOpeningInfo.GetTotalOpeningInfoList', 0x00F79FFC,
        null, function(retval) {
            summarizeMapList(retval, 'UIModelMapOpeningInfo.TotalOpeningInfoList');
        });
    attach(mod.base, 'UIModelMapOpeningInfo.SelectedMapData', 0x00F7A024,
        null, function(retval) {
            emit('UIModelMapOpeningInfo.SelectedMapData',
                summarizeMapModeData(retval));
        });
    attach(mod.base, 'UIModelMapOpeningInfo.GetDefaultMap', 0x00F7A04C,
        null, function(retval) {
            emit('UIModelMapOpeningInfo.GetDefaultMap',
                summarizeMapModeData(retval));
        });
    attach(mod.base, 'UIModelMapOpeningInfo.IsGameModeOpening', 0x00F7BCA8,
        function(args) {
            emit('UIModelMapOpeningInfo.IsGameModeOpening',
                'game_mode=' + args[1].toUInt32());
        }, function(retval) {
            emit('UIModelMapOpeningInfo.IsGameModeOpening.result',
                'open=' + retval.toInt32());
        });
    attach(mod.base, 'UIModelGroup.RequestCreateGroup', 0x010FCDF8,
        function(args) {
            emit('UIModelGroup.RequestCreateGroup',
                'map_id=' + args[1].toUInt32() +
                ' ranked=' + args[2].toInt32() +
                ' game_mode=' + args[3].toUInt32() +
                ' group_mode=' + args[4].toInt32() +
                ' difficulty=' + args[5].toInt32() +
                ' match_mode=' + args[6].toUInt32());
        });
    attach(mod.base, 'UIModelGroup.get_GameMode', 0x010FCD1C,
        null, function(retval) {
            emit('UIModelGroup.get_GameMode', 'mode=' + retval.toUInt32());
        });
    attach(mod.base, 'UIModelGroup.get_IsRankingMatch', 0x010FCC38,
        null, function(retval) {
            emit('UIModelGroup.get_IsRankingMatch', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'UILobbyNewController.OnBtnEnterGamePVEClick', 0x00C55AC8,
        function(args) { emit('UILobbyNewController.OnBtnEnterGamePVEClick', 'clicked'); });
    attach(mod.base, 'UILobbyNewController.OnBtnEnterGameCSClick', 0x00C564BC,
        function(args) { emit('UILobbyNewController.OnBtnEnterGameCSClick', 'clicked'); });
    attach(mod.base, 'UILobbyNewController.OnBtnEnterGameMGClick', 0x00C5564C,
        function(args) { emit('UILobbyNewController.OnBtnEnterGameMGClick', 'clicked'); });
    attach(mod.base, 'UILobbyNewController.OnBtnEnterGameRebornClick', 0x00C55FAC,
        function(args) { emit('UILobbyNewController.OnBtnEnterGameRebornClick', 'clicked'); });
    attach(mod.base, 'UILobbyNewController.OnBtnEnterGameHookClick', 0x00C56234,
        function(args) { emit('UILobbyNewController.OnBtnEnterGameHookClick', 'clicked'); });
    attach(mod.base, 'UILobbyNewController.OnBtnEnterGameBigHeadClick', 0x00C56744,
        function(args) { emit('UILobbyNewController.OnBtnEnterGameBigHeadClick', 'clicked'); });
    attach(mod.base, 'UILobbyNewController.OnBtnEnterGameSGClick', 0x00C56C54,
        function(args) { emit('UILobbyNewController.OnBtnEnterGameSGClick', 'clicked'); });

    // Graphics option visibility and selected values; log only enums/booleans.
    attach(mod.base, 'GameSettingData.HasHighFPSSetting', 0x0126F268,
        null, function(retval) {
            emit('GameSettingData.HasHighFPSSetting', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'GameSettingData.ShowHighFrameOption', 0x0126F3F8,
        null, function(retval) {
            emit('GameSettingData.ShowHighFrameOption', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'GameSettingData.ShowShadowOption', 0x0126F4EC,
        null, function(retval) {
            emit('GameSettingData.ShowShadowOption', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'GameSettingData.IsHighFramerate', 0x0126F0AC,
        null, function(retval) {
            emit('GameSettingData.IsHighFramerate', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'GameSettingData.IsHDGraphics', 0x0126F648,
        null, function(retval) {
            emit('GameSettingData.IsHDGraphics', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'GameSettingData.GetHighFPSSetting', 0x0126F328,
        null, function(retval) {
            emit('GameSettingData.GetHighFPSSetting', 'enum=' + retval.toInt32());
        });
    attach(mod.base, 'GameSettingData.SetHighFPSSetting', 0x01270D98,
        function(args) {
            emit('GameSettingData.SetHighFPSSetting', 'enum=' + args[1].toInt32());
        });
    attach(mod.base, 'GameSettingData.GetShadowSetting', 0x01270E74,
        null, function(retval) {
            emit('GameSettingData.GetShadowSetting', 'enum=' + retval.toInt32());
        });
    attach(mod.base, 'GameSettingData.SetQuality', 0x0126E884,
        function(args) {
            emit('GameSettingData.SetQuality', 'enum=' + args[1].toInt32());
        });
    attach(mod.base, 'GameSettingData.GetQuality', 0x0126EA30,
        function(args) {
            emit('GameSettingData.GetQuality', 'after_system_init=' + args[1].toInt32());
        }, function(retval) {
            emit('GameSettingData.GetQuality.result', 'enum=' + retval.toInt32());
        });
    attach(mod.base, 'GameSettingData.GetGraphicQuality', 0x0126EE40,
        null, function(retval) {
            emit('GameSettingData.GetGraphicQuality', 'enum=' + retval.toInt32());
        });
    attach(mod.base, 'GameFacade.SetFrameRate', 0x015FA1AC,
        function(args) {
            emit('GameFacade.SetFrameRate', 'requested_fps=' + args[1].toInt32());
        });
    attach(mod.base, 'GameFacade.GetFrameRate', 0x015FA2A4,
        null, function(retval) {
            emit('GameFacade.GetFrameRate', 'fps=' + retval.toInt32());
        });

    attach(mod.base, 'UIModelLogin.RequestLogin', 0x00F54744,
        function(args) {
            emit('UIModelLogin.RequestLogin', 'started');
        });
    attach(mod.base, 'UIModelLogin.RequestPlatformRegister', 0x00F56F20,
        function(args) {
            let nicknameLength = 'null';
            try {
                if (!args[1].isNull()) nicknameLength = args[1].add(0x08).readU32();
            } catch (e) {}
            emit('UIModelLogin.RequestPlatformRegister',
                'nickname_length=' + nicknameLength +
                ' avatar_id=' + args[2].toUInt32());
        });
    attach(mod.base, 'UIModelLogin.RequestPlatformRegister.callback', 0x00F605BC,
        function(args) {
            emit('UIModelLogin.RequestPlatformRegister.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'PlatformRegisterRes.get_success', 0x024E9770,
        null, function(retval) {
            emit('PlatformRegisterRes.get_success', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'PlatformRegisterRes.get_reason', 0x024E9780,
        null, function(retval) {
            let length = 'null';
            try { if (!retval.isNull()) length = retval.add(0x08).readU32(); } catch (e) {}
            emit('PlatformRegisterRes.get_reason', 'string_length=' + length);
        });
    // Gacha tabs and incubator/turntable result flow.
    attach(mod.base, 'ClientChestType.get_chest_id', 0x025749B4,
        null, function(retval) {
            emit('ClientChestType.get_chest_id', 'chest_id=' + retval.toUInt32());
        });
    attach(mod.base, 'ClientChestType.get_type', 0x02574C8C,
        null, function(retval) {
            emit('ClientChestType.get_type', 'lottery_type=' + retval.toInt32());
        });
    attach(mod.base, 'ClientChestType.get_forge_tab_id', 0x02574C9C,
        null, function(retval) {
            emit('ClientChestType.get_forge_tab_id', 'tab_id=' + retval.toUInt32());
        });
    attach(mod.base, 'UIGachaController.ChestID2TabIdx', 0x00C019E8,
        function(args) {
            emit('UIGachaController.ChestID2TabIdx', 'chest_id=' + args[1].toInt32());
        }, function(retval) {
            emit('UIGachaController.ChestID2TabIdx.result', 'tab_index=' + retval.toInt32());
        });
    attach(mod.base, 'UIGachaController.TabIdx2ChestID', 0x00C04C34,
        function(args) {
            emit('UIGachaController.TabIdx2ChestID', 'tab_index=' + args[1].toInt32());
        }, function(retval) {
            emit('UIGachaController.TabIdx2ChestID.result', 'chest_id=' + retval.toUInt32());
        });
    attach(mod.base, 'UIGachaController.OnGachaTabClick', 0x00C048E8,
        function(args) {
            emit('UIGachaController.OnGachaTabClick',
                'selected_tab_index=' + args[1].toInt32());
        });
    attach(mod.base, 'UIGachaController.GetGachaContent', 0x00C07750,
        function(args) {
            emit('UIGachaController.GetGachaContent',
                'lottery_type=' + args[1].toInt32());
        }, function(retval) {
            emit('UIGachaController.GetGachaContent.result',
                'content_is_null=' + retval.isNull());
        });
    attach(mod.base, 'UIGachaController.CheckGachaOpen', 0x00C03D30,
        function(args) { emit('UIGachaController.CheckGachaOpen', 'checked'); });
    attach(mod.base, 'UIGachaController.InitGachaTab', 0x00C046C8,
        function(args) { emit('UIGachaController.InitGachaTab', 'initialized'); });
    attach(mod.base, 'UIGachaNormalContent.OnSingleBuy', 0x00C264B0,
        function(args) {
            emit('UIGachaNormalContent.OnSingleBuy',
                'repurchase=' + args[1].toInt32());
        });
    attach(mod.base, 'UIGachaNormalContent.OnMultiBuy', 0x00C266E0,
        function(args) {
            emit('UIGachaNormalContent.OnMultiBuy',
                'repurchase=' + args[1].toInt32());
        });
    attach(mod.base, 'UIGachaNormalContent.OnPurchaseResult', 0x00C26910,
        function(args) {
            emit('UIGachaNormalContent.OnPurchaseResult',
                'success=' + args[1].toInt32());
        });
    attach(mod.base, 'UIGachaNormalContent.ShowDrawResult', 0x00C26334,
        function(args) {
            emit('UIGachaNormalContent.ShowDrawResult',
                'draw_type=' + args[1].toInt32() +
                ' animation=' + args[2].toInt32());
        });
    attach(mod.base, 'UIGachaTurntableContent.OnHatchingDoorClick', 0x00C32D88,
        function(args) { emit('UIGachaTurntableContent.OnHatchingDoorClick', 'clicked'); });
    attach(mod.base, 'UIGachaTurntableContent.OnSingleBuy', 0x00C30CE0,
        function(args) {
            emit('UIGachaTurntableContent.OnSingleBuy',
                'repurchase=' + args[1].toInt32());
        });
    attach(mod.base, 'UIGachaTurntableContent.OnMultiBuy', 0x00C30F08,
        function(args) {
            emit('UIGachaTurntableContent.OnMultiBuy',
                'repurchase=' + args[1].toInt32());
        });
    attach(mod.base, 'UIGachaTurntableContent.OnPurchaseResult', 0x00C31130,
        function(args) {
            emit('UIGachaTurntableContent.OnPurchaseResult',
                'success=' + args[1].toInt32());
        });
    attach(mod.base, 'UIGachaTurntableContent.ShowDrawResult', 0x00C315F8,
        function(args) {
            emit('UIGachaTurntableContent.ShowDrawResult',
                'draw_type=' + args[1].toInt32() +
                ' animation=' + args[2].toInt32());
        });
    attach(mod.base, 'UIGachaTurntableContent.Circle', 0x00C31340,
        function(args) {
            emit('UIGachaTurntableContent.Circle',
                'result_info_is_null=' + args[1].isNull());
        });
    attach(mod.base, 'UIGachaTurntableContent.OnRareProbabilityClick', 0x00C32FA0,
        function(args) { emit('UIGachaTurntableContent.OnRareProbabilityClick', 'clicked'); });
    attach(mod.base, 'UIGachaTurntableContent.ShowRareProbabilityTips', 0x00C330A8,
        function(args) { emit('UIGachaTurntableContent.ShowRareProbabilityTips', 'shown'); });

    // Response-shape telemetry: counts/flags only, never prize IDs or account values.
    attach(mod.base, 'CSGetGachaInfoRes.get_gacha_info_list', 0x0259F168,
        null, function(retval) {
            emit('CSGetGachaInfoRes.get_gacha_info_list',
                'count=' + safeListCount(retval));
        });
    attach(mod.base, 'CSLotteryRes.get_lottery_goods', 0x0259AB14,
        null, function(retval) {
            emit('CSLotteryRes.get_lottery_goods',
                'count=' + safeListCount(retval));
        });
    attach(mod.base, 'CSLotteryRes.get_reward_goods', 0x0259AB1C,
        null, function(retval) {
            emit('CSLotteryRes.get_reward_goods',
                'count=' + safeListCount(retval));
        });
    attach(mod.base, 'CSLotteryRes.get_extra_one_goods', 0x0259AB24,
        null, function(retval) {
            emit('CSLotteryRes.get_extra_one_goods',
                'count=' + safeListCount(retval));
        });
    attach(mod.base, 'CSLotteryRes.get_lottery_count_weekly', 0x0259AB2C,
        null, function(retval) {
            emit('CSLotteryRes.get_lottery_count_weekly',
                'value=' + retval.toUInt32());
        });
    attach(mod.base, 'CSLotteryRes.get_has_big_reward', 0x0259ABA4,
        null, function(retval) {
            emit('CSLotteryRes.get_has_big_reward',
                'value=' + retval.toInt32());
        });

    attach(mod.base, 'UIModelGacha.RequestGachaInfoRes', 0x010ED2E4,
        function(args) {
            emit('UIModelGacha.RequestGachaInfoRes',
                'http_option=' + args[1].toUInt32());
        });
    attach(mod.base, 'UIModelGacha.RequestGachaDescRes', 0x010EB764,
        function(args) {
            emit('UIModelGacha.RequestGachaDescRes',
                'http_option=' + args[1].toUInt32());
        });
    attach(mod.base, 'UIModelGacha.Purchase', 0x010EDC08,
        function(args) {
            lastGachaPurchaseAt = Date.now();
            emit('UIModelGacha.Purchase',
                'chest_id=' + args[1].toUInt32() +
                ' draw_type=' + args[2].toUInt32() +
                ' consume_type=' + args[3].toUInt32() +
                ' repurchase=' + args[4].toInt32());
        });
    attach(mod.base, 'UIModelGacha.Purchase.callback', 0x010F69E0,
        function(args) {
            emit('UIModelGacha.Purchase.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelGacha.RequestGachaInfoRes.callback', 0x010F5DD0,
        function(args) {
            emit('UIModelGacha.RequestGachaInfoRes.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelGacha.RequestGachaDescRes.callback', 0x010F5AF4,
        function(args) {
            emit('UIModelGacha.RequestGachaDescRes.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelGacha.RequestDoGachaSpecialExchange', 0x010ECBCC,
        function(args) {
            emit('UIModelGacha.RequestDoGachaSpecialExchange',
                'count=' + args[2].toUInt32());
        });
    attach(mod.base, 'UIModelGacha.RequestDoGachaSpecialExchange.callback', 0x010F75C4,
        function(args) {
            emit('UIModelGacha.RequestDoGachaSpecialExchange.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelGacha.ExchangeGachaExtraReward', 0x010ED908,
        function(args) {
            emit('UIModelGacha.ExchangeGachaExtraReward',
                'chest_id=' + args[1].toUInt32() +
                ' condition_num=' + args[2].toUInt32());
        });
    attach(mod.base, 'UIModelGacha.ExchangeGachaExtraReward.callback', 0x010F62A4,
        function(args) {
            emit('UIModelGacha.ExchangeGachaExtraReward.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelGacha.GetGachaResultInfo', 0x010EA224,
        function(args) {
            emit('UIModelGacha.GetGachaResultInfo',
                'chest_id=' + args[1].toUInt32());
        }, function(retval) {
            emit('UIModelGacha.GetGachaResultInfo.result',
                'result_is_null=' + retval.isNull());
        });
    attach(mod.base, 'UIModelAvatarProfile.RequestLoginGetProfile', 0x0118A470,
        function(args) {
            lastProfileRequestAt = Date.now();
            emit('UIModelAvatarProfile.RequestLoginGetProfile',
                'http_option=' + args[1].toUInt32());
        });
    attach(mod.base, 'UIModelAvatarProfile.RequestLoginGetProfile.callback', 0x0118E074,
        function(args) {
            emit('UIModelAvatarProfile.RequestLoginGetProfile.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelAvatarProfile.ChangeSelectedAvatar', 0x0118B20C,
        function(args) {
            emit('UIModelAvatarProfile.ChangeSelectedAvatar',
                'avatar_id=' + args[1].toUInt32() +
                ' from_list=' + args[2].toInt32());
        });
    attach(mod.base, 'UIModelAvatarProfile.ChangeSelectedAvatar.callback', 0x0118EEDC,
        function(args) {
            emit('UIModelAvatarProfile.ChangeSelectedAvatar.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelAvatarProfile.RequestUnlockProfile', 0x0118C4A0,
        function(args) {
            emit('UIModelAvatarProfile.RequestUnlockProfile',
                'avatar_id=' + args[1].toUInt32() +
                ' currency_type=' + args[2].toInt32());
        });
    attach(mod.base, 'UIModelAvatarProfile.RequestUnlockProfile.callback', 0x0118F33C,
        function(args) {
            emit('UIModelAvatarProfile.RequestUnlockProfile.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelAvatarProfile.RequestUseUpgradeCard', 0x0118C778,
        function(args) {
            emit('UIModelAvatarProfile.RequestUseUpgradeCard',
                'avatar_id=' + args[1].toUInt32() +
                ' card_id=' + args[2].toUInt32());
        });
    attach(mod.base, 'UIModelAvatarProfile.RequestUnLockSkillSlot', 0x0118D370,
        function(args) {
            emit('UIModelAvatarProfile.RequestUnLockSkillSlot',
                'avatar_id=' + args[1].toUInt32() +
                ' slot_index=' + args[2].toInt32() +
                ' currency_type=' + args[3].toInt32());
        });
    attach(mod.base, 'AvatarProfile.get_avatar_id', 0x024FE348,
        null, function(retval) {
            if (lastProfileRequestAt && Date.now() - lastProfileRequestAt < 5000) {
                emit('AvatarProfile.get_avatar_id', 'avatar_id=' + retval.toUInt32());
            }
        });
    attach(mod.base, 'AvatarProfile.get_clothes', 0x024FE378,
        null, function(retval) {
            if (lastProfileRequestAt && Date.now() - lastProfileRequestAt < 5000) {
                let count = 'null';
                try { if (!retval.isNull()) count = retval.add(0x0c).readU32(); } catch (e) {}
                emit('AvatarProfile.get_clothes', 'array_count=' + count);
            }
        });
    attach(mod.base, 'AvatarProfile.get_is_selected', 0x024FE390,
        null, function(retval) {
            if (lastProfileRequestAt && Date.now() - lastProfileRequestAt < 5000) {
                emit('AvatarProfile.get_is_selected', 'value=' + retval.toInt32());
            }
        });
    attach(mod.base, 'AccountInfoBasic.get_nickname', 0x024FB898,
        null, function(retval) {
            let length = 'null';
            try { if (!retval.isNull()) length = retval.add(0x08).readU32(); } catch (e) {}
            emit('AccountInfoBasic.get_nickname', 'string_length=' + length);
        });
    attach(mod.base, 'UIModelInventory.RequestBackpack', 0x01105D8C,
        function(args) {
            emit('UIModelInventory.RequestBackpack',
                'http_option=' + args[1].toUInt32());
        });
    attach(mod.base, 'UIModelInventory.RequestBackpack.callback', 0x0110D250,
        function(args) {
            emit('UIModelInventory.RequestBackpack.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelInventory.ChooseLoadOut', 0x0110AB14,
        function(args) {
            lastLoadoutChangeAt = Date.now();
            emit('UIModelInventory.ChooseLoadOut',
                'old_item=' + args[1].toUInt32() +
                ' new_item=' + args[2].toUInt32() +
                ' option=' + args[3].toInt32());
        });
    attach(mod.base, 'UIModelCollection.RequestBackpackCollection', 0x010C9DB8,
        function(args) {
            emit('UIModelCollection.RequestBackpackCollection', 'started');
        });
    attach(mod.base, 'UIModelCollection.RequestBackpackCollection.callback', 0x010CC7BC,
        function(args) {
            emit('UIModelCollection.RequestBackpackCollection.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelCollection.RequestChooseBanner', 0x010C8E38,
        function(args) {
            emit('UIModelCollection.RequestChooseBanner',
                'banner_id=' + args[1].toUInt32());
        });
    attach(mod.base, 'UIModelCollection.RequestChooseBanner.callback', 0x010CCEB0,
        function(args) {
            emit('UIModelCollection.RequestChooseBanner.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelCollection.RequestChooseHeadPic', 0x010C9594,
        function(args) {
            emit('UIModelCollection.RequestChooseHeadPic',
                'headpic_id=' + args[1].toUInt32());
        });
    attach(mod.base, 'UIModelCollection.RequestChooseHeadPic.callback', 0x010CDD50,
        function(args) {
            emit('UIModelCollection.RequestChooseHeadPic.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelCollection.RequestChooseEmote', 0x010C98F0,
        function(args) {
            emit('UIModelCollection.RequestChooseEmote',
                'slot=' + args[1].toUInt32() +
                ' emote_id=' + args[2].toUInt32());
        });
    attach(mod.base, 'UIModelCollection.RequestChooseEmote.callback', 0x010CD610,
        function(args) {
            emit('UIModelCollection.RequestChooseEmote.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelCollection.RequestChooseSlots', 0x010CA1D4,
        function(args) {
            emit('UIModelCollection.RequestChooseSlots',
                'previous_item=' + args[1].toUInt32() +
                ' item_id=' + args[2].toUInt32());
        });
    attach(mod.base, 'UIModelCollection.RequestChooseSlots.callback', 0x010CE4C4,
        function(args) {
            emit('UIModelCollection.RequestChooseSlots.callback',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull());
        });
    attach(mod.base, 'UIModelCollection.RequestChooseShow', 0x010CAA48,
        function(args) {
            emit('UIModelCollection.RequestChooseShow',
                'show_item_id=' + args[1].toUInt32());
        });
    attach(mod.base, 'UIModelLogin.CreateLoginReqInfoData', 0x00F55D64,
        function(args) {
            this.requestOut = args[1];
        }, function(retval) {
            let created = false;
            try { created = !this.requestOut.isNull() && !this.requestOut.readPointer().isNull(); } catch (e) {}
            emit('UIModelLogin.CreateLoginReqInfoData',
                'request_created=' + created);
        });
    attach(mod.base, 'UIModelLogin.ProcessMiddleLoginRes', 0x00F59838,
        function(args) {
            emit('UIModelLogin.ProcessMiddleLoginRes',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull() +
                ' login_by=' + args[3].toInt32());
        });
    attach(mod.base, 'UIModelLogin.ProcessLastLoginRes', 0x00F59FB0,
        function(args) {
            emit('UIModelLogin.ProcessLastLoginRes',
                'error=' + args[1].toInt32() +
                ' response_is_null=' + args[2].isNull() +
                ' response2_is_null=' + args[3].isNull());
        });
    attach(mod.base, 'UIModelLogin.ProcessLoginError', 0x00F58AA8,
        function(args) {
            emit('UIModelLogin.ProcessLoginError',
                'error=' + args[1].toInt32());
        });
    attach(mod.base, 'LoginReq.ctor', 0x024CA41C);
    attach(mod.base, 'LoginRes.ctor', 0x024CAC50);
    attach(mod.base, 'MajorLoginRes.ctor', 0x024CB764);
    attach(mod.base, 'MajorLoginRes.get_server_url', 0x024CB96C,
        null, function(retval) {
            let length = 'null';
            try { if (!retval.isNull()) length = retval.add(0x08).readU32(); } catch (e) {}
            emit('MajorLoginRes.get_server_url', 'string_length=' + length);
        });
    attach(mod.base, 'MajorLoginRes.get_ttl', 0x024CB95C,
        null, function(retval) {
            emit('MajorLoginRes.get_ttl', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'LoginRes.get_region', 0x024CAEB0,
        null, function(retval) {
            let length = 'null';
            try { if (!retval.isNull()) length = retval.add(0x08).readU32(); } catch (e) {}
            emit('LoginRes.get_region', 'string_length=' + length);
        });
    attach(mod.base, 'LoginRes.get_level', 0x024CAED8,
        null, function(retval) {
            emit('LoginRes.get_level', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'LoginRes.get_chat_server', 0x024CAEF8,
        null, function(retval) {
            emit('LoginRes.get_chat_server', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'LoginRes.get_voice_server', 0x024CAF30,
        null, function(retval) {
            emit('LoginRes.get_voice_server', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'LoginRes.get_region_id_mapping', 0x024CAF48,
        null, function(retval) {
            let count = 'unknown';
            try { if (!retval.isNull()) count = retval.add(0x0c).readU32(); } catch (e) {}
            emit('LoginRes.get_region_id_mapping',
                'is_null=' + retval.isNull() + ' count=' + count);
        });
    attach(mod.base, 'LoginRes.get_ping_addr_list', 0x024CB060,
        null, function(retval) {
            let count = 'unknown';
            try { if (!retval.isNull()) count = retval.add(0x0c).readU32(); } catch (e) {}
            emit('LoginRes.get_ping_addr_list',
                'is_null=' + retval.isNull() + ' count=' + count);
        });
    attach(mod.base, 'LoginRes.get_game_server_node_manager', 0x024CB08C,
        null, function(retval) {
            let count = 'unknown';
            try { if (!retval.isNull()) count = retval.add(0x0c).readU32(); } catch (e) {}
            emit('LoginRes.get_game_server_node_manager',
                'is_null=' + retval.isNull() + ' count=' + count);
        });

    // Zombie PvE world, wave, AI and boss lifecycle.
    attach(mod.base, 'PVEAISpawnPoint.ctor', 0x02344EB4);
    attach(mod.base, 'PVEAISpawnPoint.Awake', 0x02344F70);
    attach(mod.base, 'ZombieWanderingSpawnPoint.ctor', 0x025DF888);
    attach(mod.base, 'UIMapContentController.OnZombieSync', 0x014E68AC);
    attach(mod.base, 'UIHudPVEBossHPController.OnBossSpawn', 0x01AFBA70);
    attach(mod.base, 'UIHudPVEBossHPController.OnBossDead', 0x01AFBACC);
    attach(mod.base, 'UIHudPVEBossHPController.OnBossHPChanged', 0x01AFBB28,
        function(args) {
            bossHpChangeCalls++;
            if (bossHpChangeCalls === 1 || bossHpChangeCalls % 5 === 0)
                emit('UIHudPVEBossHPController.OnBossHPChanged',
                    'calls=' + bossHpChangeCalls + ' data=' + args[1]);
        });
    attach(mod.base, 'UIHudPVEBossInfoController.OnNewRoundStart', 0x01AFC6C0);
    attach(mod.base, 'UIHudPVEBossInfoController.OnBossSpawn', 0x01AFCAD8);
    attach(mod.base, 'UIHudPVEBossInfoController.OnBossDead', 0x01AFCD10);
    attach(mod.base, 'NetworkAIPawn.set_IsBoss', 0x0130BF30,
        function(args) {
            emit('NetworkAIPawn.set_IsBoss', 'value=' + args[1].toInt32());
        });
    attach(mod.base, 'NetworkAIPawn.get_IsBoss', 0x0130483C,
        function(args) {}, function(retval) {
            emit('NetworkAIPawn.get_IsBoss', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'NetworkAIZombieTank.OnUserDefineReplicationInfo', 0x01310208);
    attach(mod.base, 'NetworkAIZombieTank.ReuseInit', 0x0130FCB8);
    attach(mod.base, 'NetworkAIZombieTank.set_CurrShieldHP', 0x0130FC48,
        function(args) {
            emit('NetworkAIZombieTank.set_CurrShieldHP',
                'value=' + args[1].toInt32());
        });
    attach(mod.base, 'NetworkAIZombieTank.get_CurrShieldHP', 0x0130FA28,
        function(args) {}, function(retval) {
            bossHpReadCalls++;
            if (bossHpReadCalls === 1 || bossHpReadCalls % 30 === 0)
                emit('NetworkAIZombieTank.get_CurrShieldHP',
                    'calls=' + bossHpReadCalls + ' value=' + retval.toInt32());
        });
    attach(mod.base, 'NetworkAIZombieTank.set_CurrShieldStatus', 0x013104FC,
        function(args) {
            emit('NetworkAIZombieTank.set_CurrShieldStatus',
                'value=' + args[1].toInt32());
        });
    attach(mod.base, 'NetworkAIZombieTank.get_CurrShieldStatus', 0x0130FAD8,
        function(args) {}, function(retval) {
            emit('NetworkAIZombieTank.get_CurrShieldStatus',
                'value=' + retval.toInt32());
        });
    attach(mod.base, 'GameFacade.IsBossByType', 0x015FAA2C,
        function(args) {
            emit('GameFacade.IsBossByType', 'type=' + args[1].toInt32());
        }, function(retval) {
            emit('GameFacade.IsBossByType.result', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'LevelZombieBomb.SyncAction', 0x012E4B88);

    attach(mod.base, 'Object.FindObjectOfType<PlayerSpawnRegion>', 0x023D1408,
        null, function(retval) {
            emit('Object.FindObjectOfType<PlayerSpawnRegion>',
                'returned_null=' + retval.isNull() + ' region=' + retval);
        });

    // Spawn-region and spawn-point object construction.
    attach(mod.base, 'PlayerSpawnRegion.ctor', 0x01EE2014,
        function(args) {
            emit('PlayerSpawnRegion.ctor',
                'this=' + args[0] + ' transform=' + args[1]);
        });
    attach(mod.base, 'PlayerSpawnPoint.ctor', 0x01EE200C,
        function(args) {
            emit('PlayerSpawnPoint.ctor', 'this=' + args[0]);
        });
    attach(mod.base, 'PlayerRoundSpawnPoints.ctor', 0x01EE1F60,
        function(args) {
            emit('PlayerRoundSpawnPoints.ctor', 'this=' + args[0]);
        });

    // Room data deserialization / object creation.
    attach(mod.base, 'TCPClientMessageUtil.UnSerialize', 0x00BBEAB0,
        function(args) {
            unserializeCalls++;
            if (unserializeCalls === 1 || unserializeCalls % 30 === 0) {
                let byteCount = 'unknown';
                try {
                    if (!args[1].isNull()) byteCount = args[1].add(0x0c).readU32();
                } catch (e) {}
                emit('TCPClientMessageUtil.UnSerialize',
                    'calls=' + unserializeCalls +
                    ' byte_array_len=' + byteCount +
                    ' method_info=' + args[2]);
            }
        }, function(retval) {
            if (unserializeCalls === 1 || unserializeCalls % 30 === 0)
                emit('TCPClientMessageUtil.UnSerialize.return',
                    'returned_null=' + retval.isNull());
        });
    attach(mod.base, 'RoomJoinNtf.ctor', 0x0232D2E8);
    attach(mod.base, 'RoomJoinNtf.get_join_player_list', 0x0232D39C,
        null, function(retval) {
            let count = 'unknown';
            try {
                if (!retval.isNull()) count = retval.add(0x0c).readU32();
            } catch (e) {}
            emit('RoomJoinNtf.get_join_player_list',
                'list=' + retval + ' count=' + count);
        });
    attach(mod.base, 'RoomStateNtf.ctor', 0x0232DAEC);
    attach(mod.base, 'RoomStateNtf.get_state', 0x0232DB0C,
        null, function(retval) {
            emit('RoomStateNtf.get_state', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'RoomPlayerInfo.ctor', 0x0232D6F4);
    attach(mod.base, 'RoomPlayerInfo.get_ready', 0x0232D818,
        null, function(retval) {
            emit('RoomPlayerInfo.get_ready', 'value=' + retval.toInt32());
        });
    attach(mod.base, 'RoomPlayerInfo.get_role', 0x0232D838,
        null, function(retval) {
            emit('RoomPlayerInfo.get_role', 'value=' + retval.toInt32());
        });

    // Unity UNet object creation, owner resolution, and local-player assignment.
    // These hooks log pointers and numeric controller IDs only; no payload bytes,
    // account names, tokens, or player strings are read.
    attach(mod.base, 'ClientScene.OnObjectSpawn', 0x00EE371C,
        function(args) {
            emit('ClientScene.OnObjectSpawn', 'message=' + args[1]);
        });
    // The Unity Owner message contains two packed UInt32 fields:
    // NetworkInstanceId (netId), then playerControllerId (stored as Int16).
    attach(mod.base, 'OwnerMessage.Deserialize', 0x00F3616C,
        function(args) {
            this.ownerMessage = args[0];
        }, function() {
            try {
                if (!this.ownerMessage.isNull()) {
                    emit('OwnerMessage.Deserialize',
                        'net_id=' + this.ownerMessage.add(0x08).readU32() +
                        ' controller_id=' + this.ownerMessage.add(0x0c).readS16());
                }
            } catch (e) {
                emit('OwnerMessage.Deserialize', 'fields=unreadable');
            }
        });
    // ObjectSpawn starts with its packed NetworkInstanceId. Further fields
    // are intentionally left opaque until their version-1.39 types are mapped.
    attach(mod.base, 'ObjectSpawnMessage.Deserialize', 0x00F35DD4,
        function(args) {
            this.spawnMessage = args[0];
        }, function() {
            try {
                if (!this.spawnMessage.isNull()) {
                    const msg = this.spawnMessage;
                    const payload = msg.add(0x28).readPointer();
                    let payloadLength = 0;
                    if (!payload.isNull()) payloadLength = payload.add(0x0c).readU32();
                    emit('ObjectSpawnMessage.Deserialize',
                        'net_id=' + msg.add(0x08).readU32() +
                        ' position=(' + msg.add(0x1c).readFloat().toFixed(2) +
                        ',' + msg.add(0x20).readFloat().toFixed(2) +
                        ',' + msg.add(0x24).readFloat().toFixed(2) + ')' +
                        ' payload_len=' + payloadLength);
                }
            } catch (e) {
                emit('ObjectSpawnMessage.Deserialize', 'fields=unreadable');
            }
        });
    attach(mod.base, 'ClientScene.OnLocalClientObjectSpawn', 0x00EE7ED8,
        function(args) {
            emit('ClientScene.OnLocalClientObjectSpawn', 'identity=' + args[1]);
        });
    attach(mod.base, 'ClientScene.OnObjectSpawnFinished', 0x00EE6870,
        function(args) {
            emit('ClientScene.OnObjectSpawnFinished', 'message=' + args[1]);
        });
    attach(mod.base, 'ClientScene.ApplySpawnPayload', 0x00EE27BC,
        function(args) {
            emit('ClientScene.ApplySpawnPayload',
                'identity=' + args[1] +
                ' position=' + args[2] +
                ' payload=' + args[3] +
                ' net_id=' + args[4] +
                ' new_object=' + args[5]);
        });
    attach(mod.base, 'ClientScene.CheckForOwner', 0x00EE3240,
        function(args) {
            emit('ClientScene.CheckForOwner', 'identity=' + args[1]);
        });
    attach(mod.base, 'ClientScene.OnOwnerMessage', 0x00EEBF80,
        function(args) {
            emit('ClientScene.OnOwnerMessage', 'message=' + args[1]);
        });
    attach(mod.base, 'NetworkIdentity.OnStartClient', 0x00EE2C08,
        function(args) {
            emit('NetworkIdentity.OnStartClient', 'identity=' + args[0]);
        });
    attach(mod.base, 'NetworkIdentity.SetLocalPlayer', 0x00EEC710,
        function(args) {
            emit('NetworkIdentity.SetLocalPlayer',
                'identity=' + args[0] +
                ' controller_id=' + args[1].toInt32());
        });
    attach(mod.base, 'NetworkIdentity.OnStartAuthority', 0x00F06954,
        function(args) {
            emit('NetworkIdentity.OnStartAuthority', 'identity=' + args[0]);
        });
    attach(mod.base, 'NetworkIdentity.get_isLocalPlayer', 0x00EF4BD0,
        function(args) {
            this.identity = args[0];
        }, function(retval) {
            const value = retval.toInt32();
            if (value) emit('NetworkIdentity.isLocalPlayer', 'identity=' + this.identity + ' value=1');
        });
    attach(mod.base, 'MenuScript.SaveAndStart', 0x01B60D5C,
        function(args) {
            emit('MenuScript.SaveAndStart.enter',
                'this=' + args[0] + ' selected_char=' + args[1] +
                ' uma_string_len=' + menuUmaStringLength(mod.base));
        }, function() {
            emit('MenuScript.SaveAndStart.leave',
                'uma_string_len=' + menuUmaStringLength(mod.base));
        });
    attach(mod.base, 'PlayerSetup.OnStartLocalPlayer', 0x01B61688,
        function(args) {
            emit('PlayerSetup.OnStartLocalPlayer',
                'this=' + args[0] + ' menu_uma_string_len=' + menuUmaStringLength(mod.base));
        });
    attach(mod.base, 'PlayerSetup.RpcCreateChar', 0x01B61C70,
        function(args) {
            emit('PlayerSetup.RpcCreateChar',
                'this=' + args[0] + ' saved_player_len=' + safeReadU32(args[1], 0x08) +
                ' avatar_id=' + args[2].toUInt32());
        });
    attach(mod.base, 'PlayerSetup.CallCmdCreateChar', 0x01B61748,
        function(args) {
            playerSetupCmdDepth++;
            emit('PlayerSetup.CallCmdCreateChar',
                'this=' + args[0] + ' saved_player_len=' + safeReadU32(args[1], 0x08) +
                ' menu_uma_string_len=' + menuUmaStringLength(mod.base) +
                ' avatar_id=' + args[2].toUInt32());
        }, function() {
            playerSetupCmdDepth = Math.max(0, playerSetupCmdDepth - 1);
        });
    attach(mod.base, 'PlayerSetup.CallRpcCreateChar', 0x01B619F4,
        function(args) {
            playerSetupRpcDepth++;
            emit('PlayerSetup.CallRpcCreateChar',
                'this=' + args[0] + ' saved_player_len=' + safeReadU32(args[1], 0x08) +
                ' avatar_id=' + args[2].toUInt32());
        }, function() {
            playerSetupRpcDepth = Math.max(0, playerSetupRpcDepth - 1);
        });

    attach(mod.base, 'NetworkWriter.WritePackedUInt32', 0x00EF2560,
        function(args) {
            if (playerSetupCmdDepth || playerSetupRpcDepth) {
                emit('PlayerSetup.WritePackedUInt32',
                    'context=' + (playerSetupCmdDepth ? 'Cmd' : 'Rpc') +
                    ' value=' + args[1].toUInt32());
            }
        });
    attach(mod.base, 'NetworkWriter.WriteNetworkInstanceId', 0x00F09F98,
        function(args) {
            if (playerSetupCmdDepth || playerSetupRpcDepth) {
                emit('PlayerSetup.WriteNetworkInstanceId',
                    'value=' + args[1].toUInt32());
            }
        });
    attach(mod.base, 'NetworkWriter.WriteSavedPlayerString', 0x00F358F4,
        function(args) {
            if (playerSetupCmdDepth || playerSetupRpcDepth) {
                emit('PlayerSetup.WriteSavedPlayerString',
                    'length=' + safeReadU32(args[1], 0x08));
            }
        });
    attach(mod.base, 'NetworkBehaviour.SendCommandInternal', 0x00EF4C7C,
        function(args) {
            emit('NetworkBehaviour.SendCommandInternal',
                'name=' + safeIl2CppString(args[3]) +
                ' channel=' + args[2].toInt32() +
                ' writer=' + args[1]);
        });
    attach(mod.base, 'NetworkBehaviour.SendRPCInternal', 0x00EF5180,
        function(args) {
            emit('NetworkBehaviour.SendRPCInternal',
                'name=' + safeIl2CppString(args[3]) +
                ' channel=' + args[2].toInt32() +
                ' writer=' + args[1]);
        });
    attach(mod.base, 'NetworkServer.OnCommandMessage', 0x00F31E10,
        function(args) {
            emit('NetworkServer.OnCommandMessage', 'message=' + args[1]);
        });
    attach(mod.base, 'ClientScene.OnRPCMessage', 0x00EE86E4,
        function(args) {
            emit('ClientScene.OnRPCMessage', 'message=' + args[1]);
        });
    attach(mod.base, 'NetworkIdentity.HandleCommand', 0x00F08A10,
        function(args) {
            emit('NetworkIdentity.HandleCommand',
                'identity=' + args[0] + ' cmd_hash=' + args[1].toInt32() +
                ' reader=' + args[2]);
        });
    attach(mod.base, 'NetworkIdentity.HandleRPC', 0x00EE8D80,
        function(args) {
            emit('NetworkIdentity.HandleRPC',
                'identity=' + args[0] + ' rpc_hash=' + args[1].toInt32() +
                ' reader=' + args[2]);
        });
    attach(mod.base, 'NetworkBehaviour.InvokeCommand', 0x00EF4F7C,
        function(args) {
            emit('NetworkBehaviour.InvokeCommand',
                'behaviour=' + args[0] + ' cmd_hash=' + args[1].toInt32() +
                ' reader=' + args[2]);
        });
    attach(mod.base, 'NetworkBehaviour.InvokeRPC', 0x00EF565C,
        function(args) {
            emit('NetworkBehaviour.InvokeRPC',
                'behaviour=' + args[0] + ' rpc_hash=' + args[1].toInt32() +
                ' reader=' + args[2]);
        });
    attach(mod.base, 'NetworkBehaviour.RegisterCommandDelegate', 0x00EF5E68,
        function(args) {
            emit('NetworkBehaviour.RegisterCommandDelegate',
                'invoke_class=' + args[1] + ' cmd_hash=' + args[2].toInt32() +
                ' delegate=' + args[3]);
        });
    attach(mod.base, 'NetworkBehaviour.RegisterRpcDelegate', 0x00EF62CC,
        function(args) {
            emit('NetworkBehaviour.RegisterRpcDelegate',
                'invoke_class=' + args[1] + ' rpc_hash=' + args[2].toInt32() +
                ' delegate=' + args[3]);
        });
    attach(mod.base, 'PlayerSetup.InvokeCmdCmdCreateChar', 0x01B6233C,
        function(args) {
            emit('PlayerSetup.InvokeCmdCmdCreateChar',
                'this=' + args[0] + ' behaviour=' + args[1] +
                ' reader=' + args[2]);
        });
    attach(mod.base, 'PlayerSetup.InvokeRpcRpcCreateChar', 0x01B624D8,
        function(args) {
            emit('PlayerSetup.InvokeRpcRpcCreateChar',
                'this=' + args[0] + ' behaviour=' + args[1] +
                ' reader=' + args[2]);
        });
    attach(mod.base, 'PlayerSetup.UMAFinished', 0x01B61FEC,
        function(args) {
            emit('PlayerSetup.UMAFinished',
                'this=' + args[0] + ' thisUMA=' + safeReadPointer(args[0], 0x20) +
                ' uma_data=' + args[1]);
        });

    // UMA pipeline gates: initialization, context availability, recipe load,
    // and the completion event that should eventually call PlayerSetup.UMAFinished.
    attach(mod.base, 'UMAAvatarBase.Initialize', 0x01901440,
        function(args) {
            this.avatar = args[0];
            emit('UMAAvatarBase.Initialize.enter', 'avatar=' + args[0]);
        }, function() {
            const avatar = this.avatar;
            emit('UMAAvatarBase.Initialize.leave',
                'context=' + safeReadPointer(avatar, 0x0c) +
                ' uma_data=' + safeReadPointer(avatar, 0x10) +
                ' recipe=' + safeReadPointer(avatar, 0x14) +
                ' generator=' + safeReadPointer(avatar, 0x1c));
        });
    attach(mod.base, 'UMAContext.FindInstance', 0x019017E4,
        function() {}, function(retval) {
            emit('UMAContext.FindInstance', 'context=' + retval);
        });
    attach(mod.base, 'UMAContext.Validate', 0x01B7EDA8,
        function(args) {
            this.context = args[0];
            emit('UMAContext.Validate.enter', 'context=' + args[0]);
        }, function(retval) {
            emit('UMAContext.Validate.leave',
                'context=' + this.context + ' valid=' + retval.toInt32());
        });
    attach(mod.base, 'UMADynamicAvatar.Awake', 0x0192DBD0,
        function(args) {
            this.avatar = args[0];
            emit('UMADynamicAvatar.Awake.enter', 'avatar=' + args[0]);
        }, function() {
            const avatar = this.avatar;
            emit('UMADynamicAvatar.Awake.leave',
                'context=' + safeReadPointer(avatar, 0x0c) +
                ' uma_data=' + safeReadPointer(avatar, 0x10) +
                ' recipe=' + safeReadPointer(avatar, 0x14) +
                ' generator=' + safeReadPointer(avatar, 0x1c) +
                ' load_on_start=' + safeReadU8(avatar, 0x34));
        });
    attach(mod.base, 'UMADynamicCharacterAvatarRecipe.Load', 0x0192E110,
        function(args) {
            this.recipe = args[0];
            emit('UMADynamicCharacterAvatarRecipe.Load.enter',
                'recipe=' + args[0] + ' recipe_string_len=' +
                safeReadU32(safeReadPointer(args[0], 0x3c), 0x08) +
                ' uma_recipe=' + args[1] + ' context=' + args[2] +
                ' context_dcs=' + safeReadPointer(args[2], 0x0c));
        }, function() {
            emit('UMADynamicCharacterAvatarRecipe.Load.leave', 'recipe=' + this.recipe);
        });
    attach(mod.base, 'UMAData.add_OnCharacterCreated', 0x016CF0E0,
        function(args) {
            emit('UMAData.add_OnCharacterCreated',
                'uma_data=' + args[0] + ' delegate=' + args[1]);
        });
    attach(mod.base, 'UMAData.FireCharacterCompletedEvents', 0x016D0414,
        function(args) {
            const data = args[0];
            emit('UMAData.FireCharacterCompletedEvents',
                'uma_data=' + data +
                ' renderer=' + safeReadPointer(data, 0x0c) +
                ' generator=' + safeReadPointer(data, 0x14) +
                ' cancelled=' + safeReadU8(data, 0x3c) +
                ' uma_root=' + safeReadPointer(data, 0x50) +
                ' recipe=' + safeReadPointer(data, 0x54));
        });

    // Local player creation and network-state initialization.
    // Signature: (this, Transform*, UInt64, enum playerType, bool, Object*, MethodInfo*).
    // On ARM32 the UInt64 consumes r2/r3, so the following enum/bool are stack args.
    attach(mod.base, 'Player.CreatePlayer', 0x01002B6C,
        function(args) {
            playerCreateCalls++;
            const tid = Process.getCurrentThreadId();
            this.createThread = tid;
            activeCreateDepth[tid] = (activeCreateDepth[tid] || 0) + 1;
            createLocalCheckByThread[tid] = undefined;
            if (args[5].toInt32()) playerCreateFlagTrueCalls++;
            else playerCreateFlagFalseCalls++;
            emit('Player.CreatePlayer.enter',
                'transform=' + args[1] +
                ' flag=' + args[5].toInt32() +
                ' extra_object=' + args[6]);
        }, function(retval) {
            const tid = this.createThread;
            if (tid !== undefined) {
                activeCreateDepth[tid] = Math.max(0, (activeCreateDepth[tid] || 1) - 1);
            }
            const localCheck = createLocalCheckByThread[tid];
            delete createLocalCheckByThread[tid];
            if (retval.isNull()) {
                playerCreateNullReturns++;
            } else {
                playerCreateNonNullReturns++;
                lastPlayerObject = retval;
                createdPlayerObjects[retval.toString()] = retval;
                if (localCheck !== undefined) {
                    createdPlayerLocalStatusByPointer[retval.toString()] = localCheck;
                }
                try {
                    const mainCamera = retval.add(0x30).readPointer();
                    const characterController = retval.add(0x68).readPointer();
                    const followCamera = retval.add(0xD8).readPointer();
                    playerCameraFieldState =
                        'main_camera_null=' + mainCamera.isNull() +
                        ',character_controller_null=' + characterController.isNull() +
                        ',follow_camera_null=' + followCamera.isNull();
                } catch (e) {
                    playerCameraFieldState = 'read_error';
                }
            }
            emit('Player.CreatePlayer.exit',
                'returned_null=' + retval.isNull() +
                ' player=' + retval +
                ' camera_fields=' + playerCameraFieldState +
                ' follow_camera_getter_calls=' + followCameraGetterCalls);
        });
    attach(mod.base, 'Player.get_FollowCamera', 0x008E77A0,
        function(args) {
            this.player = args[0];
        }, function(retval) {
            followCameraGetterCalls++;
            followCameraGetterNonNullByPlayer[this.player.toString()] = !retval.isNull();
            if (!retval.isNull()) followCameraPointerByPlayer[this.player.toString()] = retval.toString();
            if (followCameraGetterCalls <= 8) {
                emit('Player.get_FollowCamera',
                    'player=' + this.player +
                    ' returned_null=' + retval.isNull() +
                    ' camera=' + retval);
            }
        });
    attach(mod.base, 'GameFacade.CurrentLocalPlayer', 0x015F6198,
        function(args) {}, function(retval) {
            localPlayerAccessorCalls++;
            if (!retval.isNull()) {
                localPlayerAccessorNonNullCalls++;
                localPlayerAccessorPointer = retval.toString();
                localPlayerAccessorMatchesFactory =
                    Object.prototype.hasOwnProperty.call(
                        createdPlayerObjects, localPlayerAccessorPointer
                    );
            }
            if (localPlayerAccessorCalls <= 20 || !retval.isNull()) {
                emit('GameFacade.CurrentLocalPlayer',
                    'returned_null=' + retval.isNull() +
                    ' matches_factory=' + localPlayerAccessorMatchesFactory);
            }
        });
    attach(mod.base, 'Player.IsLocalPlayer', 0x008D5020,
        function(args) {
            this.player = args[0].toString();
        }, function(retval) {
            const isLocal = retval.toInt32() !== 0;
            localPlayerCheckCalls++;
            if (isLocal) localPlayerTrueChecks++;
            else localPlayerFalseChecks++;
            localPlayerStatusByObject[this.player] = isLocal;
            if (localPlayerCheckCalls <= 24 || isLocal) {
                emit('Player.IsLocalPlayer',
                    'player=' + this.player + ' value=' + isLocal);
            }
        });
    attach(mod.base, 'Player.IsLocalPlayer.static', 0x008E6AAC,
        function(args) {
            this.threadId = Process.getCurrentThreadId();
            this.insideCreate = activeCreateDepth[this.threadId] > 0;
        }, function(retval) {
            const isLocal = retval.toInt32() !== 0;
            staticLocalPlayerCheckCalls++;
            if (isLocal) staticLocalPlayerTrueChecks++;
            else staticLocalPlayerFalseChecks++;
            if (this.insideCreate) {
                createLocalCheckByThread[this.threadId] = isLocal;
            }
            if (staticLocalPlayerCheckCalls <= 24 || isLocal) {
                emit('Player.IsLocalPlayer.static',
                    'value=' + isLocal + ' inside_create=' + !!this.insideCreate);
            }
        });
    attach(mod.base, 'CameraControllerBase.get_Camera', 0x017A8514,
        function(args) {
            this.controller = args[0].toString();
        }, function(retval) {
            cameraControllerGetterCalls++;
            cameraByController[this.controller] = !retval.isNull();
            if (cameraControllerGetterCalls <= 12) {
                emit('CameraControllerBase.get_Camera',
                    'controller=' + this.controller +
                    ' returned_null=' + retval.isNull() +
                    ' camera=' + retval);
            }
        });
    attach(mod.base, 'CameraControllerBase.set_Camera', 0x017CFC64,
        function(args) {
            cameraControllerSetterCalls++;
            this.controller = args[0].toString();
            cameraByController[this.controller] = !args[1].isNull();
            if (cameraControllerSetterCalls <= 12) {
                emit('CameraControllerBase.set_Camera',
                    'controller=' + this.controller +
                    ' camera_is_null=' + args[1].isNull());
            }
        });
    attach(mod.base, 'PlayerNetwork.ctor', 0x009514B8,
        function(args) {
            playerNetworkCtorCalls++;
            const tid = Process.getCurrentThreadId();
            if (activeCreateDepth[tid] > 0) playerNetworkCtorInsideCreateCalls++;
            emit('PlayerNetwork.ctor', 'this=' + args[0]);
        });
    attach(mod.base, 'PlayerNetwork.InitProperties', 0x0094EB08,
        function(args) {
            initPropertiesCalls++;
            emit('PlayerNetwork.InitProperties',
                'this=' + args[0] +
                ' properties=' + args[1] +
                ' flag=' + args[2].toInt32());
        });
    attach(mod.base, 'PlayerNetwork.SetIsInWaitingRoom', 0x0094D248, function(args) {
        waitingRoomStateCalls++;
        emit('PlayerNetwork.SetIsInWaitingRoom',
            'this=' + args[0] + ' value=' + args[1].toInt32());
    });
    attach(mod.base, 'PlayerNetwork.SyncStateWithServer', 0x0094B954,
        function(args) {
            syncStateCalls++;
            if (syncStateCalls === 1 || syncStateCalls % 30 === 0)
                emit('PlayerNetwork.SyncStateWithServer', 'calls=' + syncStateCalls);
        });
    attach(mod.base, 'PlayerNetwork.UpdateKinematics', 0x00948490,
        function(args) {
            kinematicsCalls++;
            kinematicsUpdateCalls++;
            if (kinematicsCalls === 1 || kinematicsCalls % 60 === 0)
                emit('PlayerNetwork.UpdateKinematics', 'calls=' + kinematicsCalls);
        });
    attach(mod.base, 'PlayerNetwork.ReviveInitMotionState', 0x0094AA68);
    attach(mod.base, 'Player.ReviveInitMotionState', 0x0092B290);

    console.log('[SPAWN139] all hooks installed; enter matchmaking and wait through countdown');
    return true;
}

const timer = setInterval(function() {
    if (install()) clearInterval(timer);
}, 100);
setTimeout(function() {
    if (!installed) {
        clearInterval(timer);
        console.log('[SPAWN139] timed out waiting for ' + MODULE_NAME);
    }
}, 30000);
