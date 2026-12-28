package br.com.magnoolivee.deliveryops.service;
import com.fasterxml.jackson.databind.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
/** Cliente da GitHub API publica com cache ETag e fallback honesto. */
@Service
public class GitHubClient {
  private final RestClient http;
  private final ObjectMapper mapper = new ObjectMapper();
  private final Map<String,String[]> cache = new ConcurrentHashMap<>(); // url -> [etag, body]
  public GitHubClient(@Value("${github.api-base:https://api.github.com}") String base) {
    this.http = RestClient.builder().baseUrl(base)
      .defaultHeader(HttpHeaders.ACCEPT, "application/vnd.github+json")
      .defaultHeader(HttpHeaders.USER_AGENT, "deliveryops-ai-study")
      .requestFactory(new org.springframework.http.client.SimpleClientHttpRequestFactory() {{
        setConnectTimeout((int) Duration.ofSeconds(5).toMillis());
        setReadTimeout((int) Duration.ofSeconds(10).toMillis());
      }}).build();
  }
  public record Issue(long number, String title, String state, String htmlUrl, boolean pullRequest) {}
  public List<Issue> listIssues(String owner, String repo) {
    String path = "/repos/" + owner + "/" + repo + "/issues?state=all&per_page=30";
    try {
      var spec = http.get().uri(path);
      String[] cached = cache.get(path);
      if (cached != null) spec = spec.header(HttpHeaders.IF_NONE_MATCH, cached[0]);
      ResponseEntity<String> res = spec.retrieve().toEntity(String.class);
      String body = res.getBody();
      if (res.getStatusCode() == HttpStatus.NOT_MODIFIED && cached != null) body = cached[1];
      else if (res.getHeaders().getETag() != null && body != null) cache.put(path, new String[]{res.getHeaders().getETag(), body});
      return parse(body);
    } catch (Exception e) {
      String[] cached = cache.get(path);
      if (cached != null) return parse(cached[1]); // fallback: cache, sem inventar dado
      throw new IllegalStateException("GitHub API indisponivel e sem cache: " + e.getMessage(), e);
    }
  }
  private List<Issue> parse(String body) {
    try {
      JsonNode arr = mapper.readTree(body == null ? "[]" : body);
      List<Issue> out = new ArrayList<>();
      for (JsonNode n : arr) out.add(new Issue(n.path("number").asLong(), n.path("title").asText(),
        n.path("state").asText(), n.path("html_url").asText(), n.has("pull_request")));
      return out;
    } catch (Exception e) { throw new IllegalStateException("Resposta invalida da GitHub API", e); }
  }
}
