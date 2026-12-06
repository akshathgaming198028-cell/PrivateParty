import com.android.tools.smali.dexlib2.DexFileFactory;
import com.android.tools.smali.dexlib2.Opcodes;
import com.android.tools.smali.dexlib2.iface.ClassDef;
import com.android.tools.smali.dexlib2.iface.DexFile;
import com.android.tools.smali.dexlib2.immutable.ImmutableDexFile;
import com.android.tools.smali.dexlib2.writer.pool.DexPool;
import java.io.File;
import java.util.ArrayList;
import java.util.List;

/**
 * Writes a dex without one class definition. usage: DropClass <in.dex> <out.dex> <Lcom/x/Y;>
 * Used so a duplicate class in a later dex (the login hook in classes5.dex) is the only definition.
 */
public class DropClass {
    public static void main(String[] args) throws Exception {
        String drop = args[2];
        DexFile dex = DexFileFactory.loadDexFile(new File(args[0]), Opcodes.getDefault());
        List<ClassDef> kept_classes = new ArrayList<>();
        int kept = 0, dropped = 0;
        for (ClassDef c : dex.getClasses()) {
            if (c.getType().equals(drop)) { dropped++; continue; }
            kept_classes.add(c);
            kept++;
        }
        DexFile out = new ImmutableDexFile(Opcodes.getDefault(), kept_classes);
        DexPool.writeTo(args[1], out);
        System.out.println("kept " + kept + " classes, dropped " + dropped + " (" + drop + ")");
    }
}
