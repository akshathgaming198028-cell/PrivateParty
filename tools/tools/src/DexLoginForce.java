import com.android.tools.smali.dexlib2.DexFileFactory;
import com.android.tools.smali.dexlib2.Opcode;
import com.android.tools.smali.dexlib2.Opcodes;
import com.android.tools.smali.dexlib2.iface.ClassDef;
import com.android.tools.smali.dexlib2.iface.DexFile;
import com.android.tools.smali.dexlib2.iface.Method;
import com.android.tools.smali.dexlib2.iface.MethodImplementation;
import com.android.tools.smali.dexlib2.iface.instruction.Instruction;
import com.android.tools.smali.dexlib2.immutable.ImmutableMethod;
import com.android.tools.smali.dexlib2.immutable.ImmutableMethodImplementation;
import com.android.tools.smali.dexlib2.immutable.instruction.ImmutableInstruction10x;
import com.android.tools.smali.dexlib2.immutable.instruction.ImmutableInstruction11n;
import com.android.tools.smali.dexlib2.immutable.instruction.ImmutableInstruction11x;
import com.android.tools.smali.dexlib2.immutable.instruction.ImmutableInstruction21c;
import com.android.tools.smali.dexlib2.immutable.instruction.ImmutableInstruction22c;
import com.android.tools.smali.dexlib2.immutable.instruction.ImmutableInstruction35c;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableFieldReference;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableMethodReference;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableStringReference;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableTypeReference;
import com.android.tools.smali.dexlib2.writer.pool.DexPool;
import java.io.File;
import java.util.Arrays;
import java.util.Collections;

/**
 * Replaces the body of com.garena.sdkunity.Login.onSessionProcessed(GGLoginSession, Exception)
 * with a straight success path: it builds a Login$LoginRsp carrying the local guest identity and
 * sends "OnLogin" to Unity, the same message the real success branch sends.
 *
 * usage: DexLoginForce <in.dex> <out.dex> <openId> <accessToken> <platform>
 */
public class DexLoginForce {
    static final String CLS = "Lcom/garena/sdkunity/Login;";
    static final String RSP = "Lcom/garena/sdkunity/Login$LoginRsp;";
    static final String STR = "Ljava/lang/String;";
    static final String UM = "Lcom/garena/sdkunity/UnityMessgae;";

    public static void main(String[] args) throws Exception {
        if (args.length != 5) throw new IllegalArgumentException("usage: DexLoginForce in out openId accessToken platform");
        String openId = args[2], token = args[3];
        int platform = Integer.parseInt(args[4]);
        Opcodes ops = Opcodes.getDefault();
        DexFile dex = DexFileFactory.loadDexFile(new File(args[0]), ops);
        java.util.List<ClassDef> classes = new java.util.ArrayList<>();
        int hits = 0;
        for (ClassDef c : dex.getClasses()) {
            if (!CLS.equals(c.getType())) { classes.add(c); continue; }
            java.util.List<Method> methods = new java.util.ArrayList<>();
            for (Method m : c.getMethods()) {
                if ("onSessionProcessed".equals(m.getName())) {
                    hits++;
                    methods.add(replacement(m, openId, token, platform));
                } else {
                    methods.add(m);
                }
            }
            classes.add(new com.android.tools.smali.dexlib2.immutable.ImmutableClassDef(
                    c.getType(), c.getAccessFlags(), c.getSuperclass(), c.getInterfaces(),
                    c.getSourceFile(), c.getAnnotations(), c.getFields(), methods));
        }
        if (hits != 1) throw new IllegalStateException("expected exactly one onSessionProcessed, found " + hits);
        DexFile out = new com.android.tools.smali.dexlib2.immutable.ImmutableDexFile(ops, classes);
        DexPool.writeTo(args[1], out);
        System.out.println("rewrote onSessionProcessed in " + args[0] + " -> " + args[1]);
    }

    static Method replacement(Method m, String openId, String token, int platform) {
        // registers: v0..v2 temporaries, v3 = this (Login), v4 = session, v5 = exception
        int regs = 6;
        java.util.List<Instruction> ins = Arrays.asList(
                new ImmutableInstruction21c(Opcode.NEW_INSTANCE, 0, new ImmutableTypeReference(RSP)),
                new ImmutableInstruction35c(Opcode.INVOKE_DIRECT, 2, 0, 3, 0, 0, 0,
                        new ImmutableMethodReference(RSP, "<init>", Collections.singletonList("Lcom/garena/sdkunity/Login;"), "V")),
                new ImmutableInstruction21c(Opcode.CONST_STRING, 1, new ImmutableStringReference(openId)),
                new ImmutableInstruction22c(Opcode.IPUT_OBJECT, 1, 0,
                        new ImmutableFieldReference(RSP, "openID", STR)),
                new ImmutableInstruction21c(Opcode.CONST_STRING, 1, new ImmutableStringReference(token)),
                new ImmutableInstruction22c(Opcode.IPUT_OBJECT, 1, 0,
                        new ImmutableFieldReference(RSP, "accessToken", STR)),
                new ImmutableInstruction11n(Opcode.CONST_4, 1, platform),
                new ImmutableInstruction22c(Opcode.IPUT, 1, 0,
                        new ImmutableFieldReference(RSP, "platform", "I")),
                new ImmutableInstruction35c(Opcode.INVOKE_STATIC, 0, 0, 0, 0, 0, 0,
                        new ImmutableMethodReference(UM, "getInstance", Collections.emptyList(), UM)),
                new ImmutableInstruction11x(Opcode.MOVE_RESULT_OBJECT, 1),
                new ImmutableInstruction21c(Opcode.CONST_STRING, 2, new ImmutableStringReference("OnLogin")),
                new ImmutableInstruction35c(Opcode.INVOKE_VIRTUAL, 3, 1, 2, 0, 0, 0,
                        new ImmutableMethodReference(UM, "sendToUnity", Arrays.asList(STR, "Ljava/lang/Object;"), "V")),
                new ImmutableInstruction10x(Opcode.RETURN_VOID));
        MethodImplementation impl = new ImmutableMethodImplementation(regs, ins, null, null);
        return new ImmutableMethod(m.getDefiningClass(), m.getName(), m.getParameters(), m.getReturnType(),
                m.getAccessFlags(), m.getAnnotations(), m.getHiddenApiRestrictions(), impl);
    }
}
