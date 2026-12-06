import com.android.tools.smali.dexlib2.DexFileFactory;
import com.android.tools.smali.dexlib2.Opcode;
import com.android.tools.smali.dexlib2.Opcodes;
import com.android.tools.smali.dexlib2.iface.DexFile;
import com.android.tools.smali.dexlib2.iface.instruction.Instruction;
import com.android.tools.smali.dexlib2.iface.instruction.OneRegisterInstruction;
import com.android.tools.smali.dexlib2.iface.instruction.ReferenceInstruction;
import com.android.tools.smali.dexlib2.iface.reference.Reference;
import com.android.tools.smali.dexlib2.iface.reference.StringReference;
import com.android.tools.smali.dexlib2.immutable.instruction.ImmutableInstruction21c;
import com.android.tools.smali.dexlib2.immutable.instruction.ImmutableInstruction31c;
import com.android.tools.smali.dexlib2.iface.value.EncodedValue;
import com.android.tools.smali.dexlib2.iface.value.StringEncodedValue;
import com.android.tools.smali.dexlib2.immutable.value.ImmutableStringEncodedValue;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableStringReference;
import com.android.tools.smali.dexlib2.rewriter.DexRewriter;
import com.android.tools.smali.dexlib2.rewriter.Rewriter;
import com.android.tools.smali.dexlib2.rewriter.RewriterModule;
import com.android.tools.smali.dexlib2.rewriter.Rewriters;
import com.android.tools.smali.dexlib2.writer.pool.DexPool;
import java.io.File;
import java.util.HashMap;
import java.util.Map;

/**
 * Rewrites const-string constants in a dex with dexlib2, so the string table is written in
 * the order the dex format requires. usage: DexHostRewrite <in.dex> <out.dex>
 */
public class DexHostRewrite {
    static final String LOCAL = "http://127.0.0.1:8088";
    static final Map<String, String> MAP = new HashMap<>();
    static int changed = 0;

    static {
        for (String s : new String[]{
                "https://sso.garena.com",
                "https://connect.garena.com",
                "https://testsso.garena.com",
                "https://testconnect.garena.com",
                "https://devsso.garena.com",
                "https://devconnect.garena.com",
                // region host template (e.g. 100067.connect.garena.com): without this entry the
                // SDK still calls the real internet for region calls, which fails offline
                "https://%s.connect.garena.com"}) {
            MAP.put(s, LOCAL);
        }
    }

    public static void main(String[] args) throws Exception {
        // "root" mode: only the production root URL constants (SDKConstants.getRootUrl and its
        // PRODUCTION_HOST_* fields), so the guest registration request goes to the local server
        // while the other SDK hosts stay as they are.
        if (args.length > 2 && "root".equals(args[2])) {
            MAP.clear();
            MAP.put("https://connect.garena.com", LOCAL);
            MAP.put("https://%s.connect.garena.com", LOCAL);
        }
        // "none" mode: no host changes at all, only the dex re-serialization (bisect test)
        if (args.length > 2 && "none".equals(args[2])) {
            MAP.clear();
        }
        File in = new File(args[0]);
        Opcodes opcodes = Opcodes.getDefault();
        DexFile dex = DexFileFactory.loadDexFile(in, opcodes);
        RewriterModule module = new RewriterModule() {
            @Override
            public Rewriter<Instruction> getInstructionRewriter(Rewriters rewriters) {
                final Rewriter<Instruction> base = super.getInstructionRewriter(rewriters);
                return new Rewriter<Instruction>() {
                    @Override
                    public Instruction rewrite(Instruction value) {
                        if ((value.getOpcode() == Opcode.CONST_STRING || value.getOpcode() == Opcode.CONST_STRING_JUMBO)
                                && value instanceof ReferenceInstruction) {
                            Reference r = ((ReferenceInstruction) value).getReference();
                            if (r instanceof StringReference) {
                                String repl = MAP.get(((StringReference) r).getString());
                                if (repl != null) {
                                    changed++;
                                    int reg = ((OneRegisterInstruction) value).getRegisterA();
                                    if (value.getOpcode() == Opcode.CONST_STRING_JUMBO)
                                        return new ImmutableInstruction31c(Opcode.CONST_STRING_JUMBO, reg,
                                                new ImmutableStringReference(repl));
                                    return new ImmutableInstruction21c(Opcode.CONST_STRING, reg,
                                            new ImmutableStringReference(repl));
                                }
                            }
                        }
                        return base.rewrite(value);
                    }
                };
            }
        };
        RewriterModule full = new RewriterModule() {
            @Override
            public Rewriter<Instruction> getInstructionRewriter(Rewriters rewriters) {
                return module.getInstructionRewriter(rewriters);
            }

            @Override
            public Rewriter<EncodedValue> getEncodedValueRewriter(Rewriters rewriters) {
                final Rewriter<EncodedValue> base = super.getEncodedValueRewriter(rewriters);
                return new Rewriter<EncodedValue>() {
                    @Override
                    public EncodedValue rewrite(EncodedValue value) {
                        if (value instanceof StringEncodedValue) {
                            String repl = MAP.get(((StringEncodedValue) value).getValue());
                            if (repl != null) {
                                changed++;
                                return new ImmutableStringEncodedValue(repl);
                            }
                        }
                        return base.rewrite(value);
                    }
                };
            }
        };
        DexFile out = new DexRewriter(full).getDexFileRewriter().rewrite(dex);
        DexPool.writeTo(args[1], out);
        System.out.println("rewrote const-string constants: " + changed);
    }
}
