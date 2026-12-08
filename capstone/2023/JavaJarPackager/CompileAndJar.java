
import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.File;

public class CompileAndJar {

    public static void main(String[] args) {


        if (args.length < 1) {
            System.err.println("Usage: CompileAndJar <path-to-source>");
            System.exit(1);
        }
        String[] actualArgs = args[0].split(" ");
        File path_to_source = new File(actualArgs[0]);
        System.out.println(path_to_source);
        String main_name = actualArgs[1];
        String path_to_main = (main_name.toString().replace('.', File.separatorChar)) + ".java";
        String firstDir = main_name.substring(0, main_name.indexOf('.'));

        if (!path_to_source.isDirectory()){
            System.err.println("No such directory " + path_to_source);
            System.exit(1);
        }

        try {
            System.out.println("Compiling Source Code ...");
            runProcess("javac -sourcepath " + path_to_source + " -d target src" + File.separator + path_to_main);//. is classpath
            System.out.println("Compilation Process Completed.");
            System.out.println("Packaging class files into jar file...");
            runProcess("jar cfe Program.jar " + main_name + " -C target " + firstDir);//Main is user sepcified main class
            System.out.println("Jar Process Completed");
            System.out.println("Test Run of the Executable jar file");
            runProcess("java -jar Program.jar");//test run of jar file
            System.out.println("Execution completed");
        } catch (Exception e) {
            e.printStackTrace();
        }
        
    }
    private static void printLines(String cmd, InputStream ins) throws Exception {
        String line = null;
        BufferedReader in = new BufferedReader(
            new InputStreamReader(ins));
        while ((line = in.readLine()) != null) {
            System.out.println(cmd + " " + line);
        }
      }

      private static void runProcess(String command) throws Exception {
        Process pro = Runtime.getRuntime().exec(command);
        printLines(command + " stdout:", pro.getInputStream());
        printLines(command + " stderr:", pro.getErrorStream());
        pro.waitFor();
        System.out.println(command + " exitValue() " + pro.exitValue());
      }

}