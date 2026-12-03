import com.android.tools.smali.dexlib2.DexFileFactory;
import com.android.tools.smali.dexlib2.Opcodes;
import com.android.tools.smali.dexlib2.iface.*;
import com.android.tools.smali.dexlib2.iface.instruction.Instruction;
import com.android.tools.smali.dexlib2.iface.instruction.ReferenceInstruction;
import com.android.tools.smali.dexlib2.iface.reference.Reference;
import com.android.tools.smali.dexlib2.iface.reference.StringReference;
import com.android.tools.smali.dexlib2.iface.value.EncodedValue;
import com.android.tools.smali.dexlib2.iface.value.StringEncodedValue;
import java.io.File;
import java.util.*;

/** Counts where the Garena host strings are used in a dex. usage: DexStringUsage <dex> */
public class DexStringUsage {
    public static void main(String[] args) throws Exception {
        DexFile dex = DexFileFactory.loadDexFile(new File(args[0]), Opcodes.getDefault());
        Set<String> targets = new HashSet<>(Arrays.asList(
                "https://sso.garena.com", "https://connect.garena.com", "https://testsso.garena.com",
                "https://testconnect.garena.com", "https://devsso.garena.com", "https://devconnect.garena.com"));
        Map<String, Integer> byWhere = new TreeMap<>();
        for (ClassDef c : dex.getClasses()) {
            for (Field f : c.getStaticFields()) {
                EncodedValue v = f.getInitialValue();
                if (v instanceof StringEncodedValue && targets.contains(((StringEncodedValue) v).getValue()))
                    byWhere.merge("static-field-init", 1, Integer::sum);
            }
            for (Method m : c.getMethods()) {
                MethodImplementation impl = m.getImplementation();
                if (impl == null) continue;
                for (Instruction ins : impl.getInstructions()) {
                    if (ins instanceof ReferenceInstruction) {
                        Reference r = ((ReferenceInstruction) ins).getReference();
                        if (r instanceof StringReference && targets.contains(((StringReference) r).getString()))
                            byWhere.merge(ins.getOpcode().name, 1, Integer::sum);
                    }
                }
            }
        }
        System.out.println(byWhere);
    }
}
