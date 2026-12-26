import java.io.FileOutputStream;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import java.util.zip.ZipOutputStream;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.ClassVisitor;
import org.objectweb.asm.ClassWriter;
import org.objectweb.asm.Opcodes;

/**
 * The SDK's android.jar plus the few internal members the link app uses, to compile it outside the Android tree. Names,
 * types and values are those of the system's framework, which has the real ones on the computer.
 *   java -cp asm.jar HiddenApi.java ANDROID.jar OUT.jar
 */
public class HiddenApi {
    record Field(String name, String type, int access, Object value) {}

    record Method(String name, String type) {}

    static final int CONSTANT = Opcodes.ACC_PUBLIC | Opcodes.ACC_STATIC | Opcodes.ACC_FINAL;

    static final Map<String, List<Object>> HIDDEN = Map.of(
            "android/os/UserHandle", List.of(new Field("SYSTEM", "Landroid/os/UserHandle;", CONSTANT, null)),
            "android/app/NotificationManager",
            List.of(new Method("setNotificationListenerAccessGranted", "(Landroid/content/ComponentName;ZZ)V")),
            "android/view/MotionEvent", List.of(new Method("setActionButton", "(I)V")),
            "android/view/WindowManager$LayoutParams",
            List.of(new Field("TYPE_SECURE_SYSTEM_OVERLAY", "I", CONSTANT, 2015),
                    new Field("PRIVATE_FLAG_NO_MOVE_ANIMATION", "I", CONSTANT, 64),
                    new Field("privateFlags", "I", Opcodes.ACC_PUBLIC, null)),
            "android/hardware/input/InputManager",
            List.of(new Field("INJECT_INPUT_EVENT_MODE_ASYNC", "I", CONSTANT, 0),
                    new Method("injectInputEvent", "(Landroid/view/InputEvent;I)Z")));

    static byte[] extend(byte[] original, List<Object> members) {
        ClassWriter writer = new ClassWriter(0);
        new ClassReader(original).accept(new ClassVisitor(Opcodes.ASM9, writer) {
            @Override
            public void visitEnd() {
                for (Object member : members) {
                    if (member instanceof Field f) {
                        cv.visitField(f.access(), f.name(), f.type(), null, f.value()).visitEnd();
                    } else if (member instanceof Method m) {
                        var code = cv.visitMethod(Opcodes.ACC_PUBLIC, m.name(), m.type(), null, null);
                        code.visitCode();
                        code.visitInsn(Opcodes.ACONST_NULL);
                        code.visitInsn(Opcodes.ATHROW);
                        code.visitMaxs(1, 4);
                        code.visitEnd();
                    }
                }
                super.visitEnd();
            }
        }, 0);
        return writer.toByteArray();
    }

    public static void main(String[] args) throws Exception {
        try (ZipFile in = new ZipFile(args[0]); ZipOutputStream out = new ZipOutputStream(new FileOutputStream(args[1]))) {
            for (ZipEntry entry : Collections.list(in.entries())) {
                byte[] data = in.getInputStream(entry).readAllBytes();
                List<Object> members = HIDDEN.get(entry.getName().replace(".class", ""));
                out.putNextEntry(new ZipEntry(entry.getName()));
                out.write(members == null ? data : extend(data, members));
            }
        }
    }
}
