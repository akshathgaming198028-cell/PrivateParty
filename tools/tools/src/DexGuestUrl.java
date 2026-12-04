import com.android.tools.smali.dexlib2.DexFileFactory;
import com.android.tools.smali.dexlib2.Opcode;
import com.android.tools.smali.dexlib2.Opcodes;
import com.android.tools.smali.dexlib2.iface.DexFile;
import com.android.tools.smali.dexlib2.iface.Method;
import com.android.tools.smali.dexlib2.iface.instruction.Instruction;
import com.android.tools.smali.dexlib2.immutable.ImmutableMethod;
import com.android.tools.smali.dexlib2.immutable.ImmutableMethodImplementation;
import com.android.tools.smali.dexlib2.immutable.instruction.ImmutableInstruction11x;
import com.android.tools.smali.dexlib2.immutable.instruction.ImmutableInstruction21c;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableStringReference;
import com.android.tools.smali.dexlib2.rewriter.DexRewriter;
import com.android.tools.smali.dexlib2.rewriter.Rewriter;
import com.android.tools.smali.dexlib2.rewriter.RewriterModule;
import com.android.tools.smali.dexlib2.rewriter.Rewriters;
import com.android.tools.smali.dexlib2.writer.pool.DexPool;
import java.io.File;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Replaces the bodies of the two SDK guest URL builders with a fixed local URL, leaving every
 * other method (including the root URL used at startup) untouched.
 * usage: DexGuestUrl <in.dex> <out.dex> <localBase e.g. http://127.0.0.1:8088>
 */
public class DexGuestUrl {
    static final String CLASS = "Lcom/beetalk/sdk/SDKConstants;";
    static final Map<String, String> PATHS = new HashMap<>();

    public static void main(String[] args) throws Exception {
        String base = args[2];
        PATHS.put("getRegisterGuestAccountURL", base + "/oauth/guest/register");
        PATHS.put("getGuestGrantTokenURL", base + "/oauth/guest/token/grant");
        DexFile dex = DexFileFactory.loadDexFile(new File(args[0]), Opcodes.getDefault());
        final int[] changed = {0};
        RewriterModule module = new RewriterModule() {
            @Override
            public Rewriter<Method> getMethodRewriter(Rewriters rewriters) {
                final Rewriter<Method> base = super.getMethodRewriter(rewriters);
                return new Rewriter<Method>() {
                    @Override
                    public Method rewrite(Method m) {
                        String url = CLASS.equals(m.getDefiningClass()) ? PATHS.get(m.getName()) : null;
                        if (url == null || !m.getParameterTypes().isEmpty()) return base.rewrite(m);
                        List<Instruction> insns = java.util.Arrays.asList(
                                (Instruction) new ImmutableInstruction21c(Opcode.CONST_STRING, 0, new ImmutableStringReference(url)),
                                (Instruction) new ImmutableInstruction11x(Opcode.RETURN_OBJECT, 0));
                        ImmutableMethodImplementation impl = new ImmutableMethodImplementation(1, insns,
                                Collections.emptyList(), Collections.emptyList());
                        changed[0]++;
                        return new ImmutableMethod(m.getDefiningClass(), m.getName(), m.getParameters(), m.getReturnType(),
                                m.getAccessFlags(), m.getAnnotations(), m.getHiddenApiRestrictions(), impl);
                    }
                };
            }
        };
        DexFile out = new DexRewriter(module).getDexFileRewriter().rewrite(dex);
        DexPool.writeTo(args[1], out);
        System.out.println("replaced method bodies: " + changed[0]);
    }
}
