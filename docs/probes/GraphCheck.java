import GraphBuilder.GraphBuilder;
import java.io.OutputStream;
import java.io.PrintStream;

/** Check repeated imports of the upstream three-input AND example. */
public class GraphCheck {
    public static void main(String[] args) {
        System.setOut(new PrintStream(OutputStream.nullOutputStream()));
        for (int run = 0; run < 4; run++) {
            long start = System.nanoTime();
            for (int i = 0; i < 1000; i++) {
                var vertices = GraphBuilder.buildGraph(args[0]).getVertices();
                int edges = vertices.stream().mapToInt(v -> v.getNext().size()).sum();
                if (vertices.size() != 6 || edges != 5) {
                    throw new AssertionError(vertices.size() + " vertices, " + edges + " edges");
                }
            }
            System.err.println((System.nanoTime() - start) / 1e6 + " ms");
        }
    }
}
