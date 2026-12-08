# JavaJarPackager
Given a directory with java source files and the fully qualified class name of the Main class,
The JavaJarPackager will compile that code and place it in a target directory. It will then 
package the class files into an executable jar file called `Program.jar` in the current working directory (in JavaJarPackager)

Note: the source files in the src directory are the example files that JavaJarPackager can work with
Note: you need to place the command line arguments (the source directory and the Main class name) to JavaJarPackager in string quotes (" ")
run using 

`javac JavaJarPackager.java`
`java -cp . JavaJarPackager "<source_directory> <fully_qualified_name_Main_Class>"`

Execution command for our example
`java -cp . JavaJarPackager "src edu.yu.Main"`
(src is the directory of our java source code)
