package docker.utils;

import java.io.File;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.io.PrintStream;
import java.io.PrintWriter;

/**
 * Emit code for Docker-Compose File.
 */
public class CodeGenerator {
    private final PrintStream objectFile;
    private int length;          // length of the code line
    private int position;        // position in the code line
    private String indentation;  // indentation of the code line
    private boolean needLF;      // true if a line feed is needed, else false

    /**
     * Constructor.
     *
     */
    public CodeGenerator() {
        File file = new File("docker-compose.yml");
        try {
            file.createNewFile();
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
        try {
            this.objectFile = new PrintStream(file);
        } catch (FileNotFoundException e) {
            throw new RuntimeException(e);
        }

        length = 0;
        position = 0;
        indentation = "";
        needLF = false;
    }

    /**
     * Close the object file.
     */
    void close() {
        objectFile.close();
    }

    /**
     * Emit a line feed if needed.
     */
    public void lfIfNeeded() {
        if (needLF) {
            objectFile.println();
            objectFile.flush();
            length = 0;
            needLF = false;
        }
    }

    /**
     * Emit some code.
     *
     * @param code the code to emit.
     */
    public void emit(String code) {
        objectFile.print(code);
        objectFile.flush();
        length += code.length();
        needLF = true;
    }

    /**
     * Emit the start of a new line of code with indentation.
     */
    public void emitStart() {
        lfIfNeeded();
        emit(indentation);
        position = 0;
    }

    /**
     * Emit the start of a new line with indentation and some code.
     *
     * @param code the code to emit.
     */
    public void emitStart(String code) {
        lfIfNeeded();
        emit(indentation + code);
        position = 0;
    }

    /**
     * Emit a blank code line.
     */
    public void emitLine() {
        lfIfNeeded();
        objectFile.println();
        objectFile.flush();

        length = 0;
        position = 0;
        needLF = false;
    }

    /**
     * Emit a complete line of code with indentation.
     *
     * @param code the code to emit.
     */
    public void emitLine(String code) {
        lfIfNeeded();
        objectFile.println(indentation + code);
        objectFile.flush();

        length = 0;
        position = 0;
        needLF = false;
    }

    /**
     * Emit some code to end a line.
     *
     * @param code the code to emit.
     */
    public void emitEnd(String code) {
        objectFile.println(code);
        objectFile.flush();

        length = 0;
        position = 0;
        needLF = false;
    }

    /**
     * Emit a comment line with indentation.
     *
     * @param text the comment text.
     */
    public void emitCommentLine(String text) {
        emitLine(indentation + "// " + text);
        needLF = false;
    }

    /**
     * Increase the indentation.
     */
    public void indent() {
        indentation += "  ";
    }

    /**
     * Decrease the indentation.
     */
    public void dedent() {
        indentation = indentation.substring(2);
    }

    /**
     * Mark a position in the code line for indentation of the second line
     * after a potential line split.
     */
    public void mark() {
        position = length;
    }

}
