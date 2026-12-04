import com.android.tools.smali.dexlib2.DexFileFactory;
import com.android.tools.smali.dexlib2.Opcode;
import com.android.tools.smali.dexlib2.Opcodes;
import com.android.tools.smali.dexlib2.builder.BuilderInstruction;
import com.android.tools.smali.dexlib2.builder.Label;
import com.android.tools.smali.dexlib2.builder.MutableMethodImplementation;
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction10x;
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction11n;
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction11x;
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction21c;
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction21t;
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction22c;
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction35c;
import com.android.tools.smali.dexlib2.iface.ClassDef;
import com.android.tools.smali.dexlib2.iface.DexFile;
import com.android.tools.smali.dexlib2.iface.Field;
import com.android.tools.smali.dexlib2.iface.Method;
import com.android.tools.smali.dexlib2.immutable.ImmutableClassDef;
import com.android.tools.smali.dexlib2.immutable.ImmutableDexFile;
import com.android.tools.smali.dexlib2.immutable.ImmutableField;
import com.android.tools.smali.dexlib2.immutable.ImmutableMethod;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableFieldReference;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableMethodReference;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableStringReference;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableTypeReference;
import com.android.tools.smali.dexlib2.writer.pool.DexPool;
import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/**
 * Guest-tap-only login success for 1.39.
 *
 * 1. Adds a static boolean field Login.guestTap.
 * 2. Prepends "guestTap = true" to Login.login(int, boolean), the game's login entry point.
 * 3. Replaces Login.onSessionProcessed(GGLoginSession, Exception) with: if guestTap is set,
 *    send "OnLogin" to Unity with the local guest identity; otherwise do nothing. Startup
 *    session callbacks therefore never report a login, which is what stock 1.39 does when
 *    no login has been requested.
 *
 * usage: DexLoginForce <in.dex> <out.dex> <openId> <accessToken> <platform>
 */
public class DexLoginForce {
    static final String CLS = "Lcom/garena/sdkunity/Login;";
    static final String RSP = "Lcom/garena/sdkunity/Login$LoginRsp;";
    static final String STR = "Ljava/lang/String;";
    static final String UM = "Lcom/garena/sdkunity/UnityMessgae;";
    // Flag lives in an existing public static boolean (AppLogger.ENABLED, logging switch), so Login's field layout is unchanged.
    static final String FLAG_CLS = "Lcom/garena/android/gpns/utility/AppLogger;";
    static final String FLAG = "ENABLED";

    static String openId, token, mode = "all";
    static int platform;

    public static void main(String[] args) throws Exception {
        if (args.length < 5) throw new IllegalArgumentException("usage: DexLoginForce in out openId accessToken platform");
        openId = args[2];
        token = args[3];
        platform = Integer.parseInt(args[4]);
        if (args.length > 5) mode = args[5];  // all | field | login | session
        Opcodes ops = Opcodes.getDefault();
        DexFile dex = DexFileFactory.loadDexFile(new File(args[0]), ops);
        List<ClassDef> classes = new ArrayList<>();
        int loginHits = 0, sessionHits = 0;
        for (ClassDef c : dex.getClasses()) {
            if (!CLS.equals(c.getType())) { classes.add(c); continue; }
            List<Field> fields = new ArrayList<>();
            for (Field f : c.getFields()) fields.add(f);
            if (mode.equals("field")) fields.add(new ImmutableField(CLS, "guestTap", "Z", 0x0009, null, null, Collections.emptySet()));
            List<Method> methods = new ArrayList<>();
            for (Method m : c.getMethods()) {
                if ("login".equals(m.getName()) && m.getImplementation() != null && (mode.equals("all") || mode.equals("login"))) {
                    loginHits++;
                    methods.add(withFlagSet(m));
                } else if ("onSessionProcessed".equals(m.getName()) && (mode.equals("all") || mode.equals("session"))) {
                    sessionHits++;
                    methods.add(replacement(m));
                } else {
                    methods.add(m);
                }
            }
            classes.add(new ImmutableClassDef(c.getType(), c.getAccessFlags(), c.getSuperclass(), c.getInterfaces(),
                    c.getSourceFile(), c.getAnnotations(), fields, methods));
        }
        if (mode.equals("all") && (loginHits != 1 || sessionHits != 1))
            throw new IllegalStateException("expected one login and one onSessionProcessed, found " + loginHits + " and " + sessionHits);
        DexFile out = new ImmutableDexFile(ops, classes);
        DexPool.writeTo(args[1], out);
        System.out.println("rewrote Login in " + args[0] + " -> " + args[1]);
    }

    static ImmutableFieldReference flagRef() {
        return new ImmutableFieldReference(FLAG_CLS, FLAG, "Z");
    }

    /**
     * Prepends: if (autoLogin) skip; v0 = 1; Login.guestTap = v0.
     * login(int platform, boolean autoLogin): autoLogin is the last parameter register.
     * The startup auto-login passes autoLogin = true, so only a manual tap sets the flag.
     */
    static Method withFlagSet(Method m) {
        MutableMethodImplementation impl = new MutableMethodImplementation(m.getImplementation());
        int regs = impl.getRegisterCount();
        if (regs <= paramSlots(m) || !"Z".equals(m.getParameterTypes().get(1)))
            throw new IllegalStateException("login signature is not (int, boolean) with a free local");
        int autoReg = regs - 1;
        impl.addInstruction(0, new BuilderInstruction21c(Opcode.SPUT_BOOLEAN, 0, flagRef()));
        impl.addInstruction(0, new BuilderInstruction11n(Opcode.CONST_4, 0, 1));
        Label original = impl.newLabelForIndex(2);
        impl.addInstruction(0, new BuilderInstruction21t(Opcode.IF_NEZ, autoReg, original));
        return new ImmutableMethod(m.getDefiningClass(), m.getName(), m.getParameters(), m.getReturnType(),
                m.getAccessFlags(), m.getAnnotations(), m.getHiddenApiRestrictions(), impl);
    }

    static int paramSlots(Method m) {
        int n = m.getParameterTypes().size();
        return n + ((m.getAccessFlags() & 0x0008) == 0 ? 1 : 0);
    }

    static Method replacement(Method m) {
        // registers: v0..v2 temporaries, v3 = this (Login), v4 = session, v5 = exception
        MutableMethodImplementation impl = new MutableMethodImplementation(6);
        List<BuilderInstruction> body = Arrays.asList(
                new BuilderInstruction21c(Opcode.NEW_INSTANCE, 0, new ImmutableTypeReference(RSP)),
                new BuilderInstruction35c(Opcode.INVOKE_DIRECT, 2, 0, 3, 0, 0, 0,
                        new ImmutableMethodReference(RSP, "<init>", Collections.singletonList("Lcom/garena/sdkunity/Login;"), "V")),
                new BuilderInstruction21c(Opcode.CONST_STRING, 1, new ImmutableStringReference(openId)),
                new BuilderInstruction22c(Opcode.IPUT_OBJECT, 1, 0, new ImmutableFieldReference(RSP, "openID", STR)),
                new BuilderInstruction21c(Opcode.CONST_STRING, 1, new ImmutableStringReference(token)),
                new BuilderInstruction22c(Opcode.IPUT_OBJECT, 1, 0, new ImmutableFieldReference(RSP, "accessToken", STR)),
                new BuilderInstruction11n(Opcode.CONST_4, 1, platform),
                new BuilderInstruction22c(Opcode.IPUT, 1, 0, new ImmutableFieldReference(RSP, "platform", "I")),
                new BuilderInstruction35c(Opcode.INVOKE_STATIC, 0, 0, 0, 0, 0, 0,
                        new ImmutableMethodReference(UM, "getInstance", Collections.emptyList(), UM)),
                new BuilderInstruction11x(Opcode.MOVE_RESULT_OBJECT, 1),
                new BuilderInstruction21c(Opcode.CONST_STRING, 2, new ImmutableStringReference("OnLogin")),
                new BuilderInstruction35c(Opcode.INVOKE_VIRTUAL, 3, 1, 2, 0, 0, 0,
                        new ImmutableMethodReference(UM, "sendToUnity", Arrays.asList(STR, "Ljava/lang/Object;"), "V")));
        // if (!Login.guestTap) return;  -- startup callbacks do nothing
        impl.addInstruction(new BuilderInstruction21c(Opcode.SGET_BOOLEAN, 0, flagRef()));
        impl.addInstruction(new BuilderInstruction21t(Opcode.IF_EQZ, 0, impl.newLabelForIndex(0)));
        for (BuilderInstruction i : body) impl.addInstruction(i);
        impl.addInstruction(new BuilderInstruction10x(Opcode.RETURN_VOID));
        // point the branch at the return-void, which is instruction 2 + body.size()
        Label end = impl.newLabelForIndex(2 + body.size());
        impl.replaceInstruction(1, new BuilderInstruction21t(Opcode.IF_EQZ, 0, end));
        return new ImmutableMethod(m.getDefiningClass(), m.getName(), m.getParameters(), m.getReturnType(),
                m.getAccessFlags(), m.getAnnotations(), m.getHiddenApiRestrictions(), impl);
    }
}
