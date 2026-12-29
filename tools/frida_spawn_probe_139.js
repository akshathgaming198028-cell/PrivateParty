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

function emit(name, details) {
    counts[name] = (counts[name] || 0) + 1;
    const elapsed = Date.now() - startedAt;
    const suffix = details ? ' ' + details : '';
    console.log('[SPAWN139 +' + elapsed + 'ms tid=' + Process.getCurrentThreadId() +
        '] ' + name + ' #' + counts[name] + suffix);
}

function methodAddress(base, offset) {
    const raw = base.add(offset);
    // These metadata addresses are for the ARM32 IL2CPP image. Frida needs
    // the Thumb bit set for ARM32 Thumb code pointers.
    return Process.arch === 'arm' ? raw.add(1) : raw;
}

function attach(base, name, offset, onEnter) {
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
            }
        });
        console.log('[SPAWN139] hooked ' + name + ' @ ' + address);
    } catch (e) {
        console.log('[SPAWN139] FAILED ' + name + ': ' + e);
    }
}

function install() {
    if (installed) return true;
    const mod = Process.findModuleByName(MODULE_NAME);
    if (!mod) return false;
    installed = true;
    console.log('[SPAWN139] module=' + MODULE_NAME +
        ' base=' + mod.base + ' arch=' + Process.arch);

    // Waiting-room response bookkeeping.
    attach(mod.base, 'WaitingResponseHandler.ctor', 0x01D875E4);
    attach(mod.base, 'WaitingResponseHandler.Init', 0x01D87690);

    // Spawn-region and spawn-point object construction.
    attach(mod.base, 'PlayerSpawnRegion.ctor', 0x01EE2014);
    attach(mod.base, 'PlayerSpawnPoint.ctor', 0x01EE200C);
    attach(mod.base, 'PlayerRoundSpawnPoints.ctor', 0x01EE1F60);

    // Room data deserialization / object creation.
    attach(mod.base, 'TCPClientMessageUtil.UnSerialize.RoomStateNtf', 0x00BBEAB0);
    attach(mod.base, 'RoomStateNtf.ctor', 0x0232DAEC);
    attach(mod.base, 'RoomPlayerInfo.ctor', 0x0232D6F4);

    // Local player creation and network-state initialization.
    attach(mod.base, 'Player.CreatePlayer', 0x01002B6C);
    attach(mod.base, 'PlayerNetwork.InitProperties', 0x0094EB08);
    attach(mod.base, 'PlayerNetwork.SetIsInWaitingRoom', 0x0094D248, function(args) {
        emit('PlayerNetwork.SetIsInWaitingRoom',
            'this=' + args[0] + ' value=' + args[1].toInt32());
    });
    attach(mod.base, 'PlayerNetwork.SyncStateWithServer', 0x0094B954);
    attach(mod.base, 'PlayerNetwork.UpdateKinematics', 0x00948490);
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
