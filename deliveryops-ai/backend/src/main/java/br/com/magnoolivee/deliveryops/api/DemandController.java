package br.com.magnoolivee.deliveryops.api;
import br.com.magnoolivee.deliveryops.domain.*;
import br.com.magnoolivee.deliveryops.repository.*;
import br.com.magnoolivee.deliveryops.service.*;
import jakarta.validation.Valid;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import java.util.*;
import static br.com.magnoolivee.deliveryops.domain.Enums.*;
@RestController @RequestMapping("/api") @CrossOrigin(origins="*")
public class DemandController {
  private final DemandRepository demands; private final SprintRepository sprints;
  private final AuditEventRepository audit; private final RiskScoreService risk; private final GitHubClient github;
  public DemandController(DemandRepository d, SprintRepository s, AuditEventRepository a, RiskScoreService r, GitHubClient g){
    demands=d; sprints=s; audit=a; risk=r; github=g; }
  private long loadOf(String assignee){
    if (assignee == null) return 0;
    return demands.findAll().stream().filter(x -> assignee.equals(x.getAssignee()) && x.getStatus()!=DemandStatus.CONCLUIDO).count();
  }
  private Dtos.DemandView view(Demand d){ return Dtos.DemandView.of(d, risk.evaluate(d, loadOf(d.getAssignee()))); }
  @GetMapping("/demands") public List<Dtos.DemandView> list(){
    return demands.findAllByOrderByCreatedAtDesc().stream().map(this::view).toList(); }
  @PostMapping("/demands") public ResponseEntity<Dtos.DemandView> create(@Valid @RequestBody Dtos.CreateDemand in){
    Demand d = demands.save(new Demand(in.title(), in.description(), in.type(), DemandStatus.BACKLOG, in.priority(),
      in.assignee(), sprints.findFirstByActiveTrue().orElse(null), in.blocked(), null, "MANUAL", null));
    audit.save(new AuditEvent(d.getId(), "CRIADA", d.getTitle()));
    return ResponseEntity.status(HttpStatus.CREATED).body(view(d));
  }
  @PostMapping("/demands/{id}/advance") public Dtos.DemandView advance(@PathVariable Long id){
    Demand d = demands.findById(id).orElseThrow(() -> new NoSuchElementException("demanda " + id + " nao encontrada"));
    String from = d.getStatus().name(); d.advance(); demands.save(d);
    audit.save(new AuditEvent(d.getId(), "AVANCOU", from + " -> " + d.getStatus()));
    return view(d);
  }
  @GetMapping("/dashboard") public Dtos.Dashboard dashboard(){
    List<Demand> all = demands.findAll();
    List<Dtos.DemandView> attack = all.stream().filter(d -> d.getStatus()!=DemandStatus.CONCLUIDO)
      .map(this::view).sorted(Comparator.comparingInt(v -> -v.risk().score())).limit(5).toList();
    return new Dtos.Dashboard(all.size(),
      all.stream().filter(d -> d.getStatus()!=DemandStatus.CONCLUIDO).count(),
      all.stream().filter(d -> d.getType()==DemandType.INCIDENTE && d.getPriority()==Priority.CRITICA && d.getStatus()!=DemandStatus.CONCLUIDO).count(),
      all.stream().filter(d -> d.isBlocked() && d.getStatus()!=DemandStatus.CONCLUIDO).count(),
      demands.countInOverloadedQueues(), demands.countByStatus(), demands.openLoadByAssignee(), attack);
  }
  @PostMapping("/github/import") public Dtos.ImportResult importGithub(@RequestParam String owner, @RequestParam String repo){
    var issues = github.listIssues(owner, repo); int created=0, skipped=0;
    for (var issue : issues) {
      String externalId = "github:" + owner + "/" + repo + "#" + issue.number();
      if (demands.findByExternalId(externalId).isPresent()) { skipped++; continue; } // idempotencia
      Demand d = demands.save(new Demand(issue.title(), "Importado da GitHub API publica",
        issue.pullRequest() ? DemandType.TAREFA : DemandType.INCIDENTE,
        "closed".equals(issue.state()) ? DemandStatus.CONCLUIDO : DemandStatus.BACKLOG,
        Priority.MEDIA, null, sprints.findFirstByActiveTrue().orElse(null), false, externalId, "GITHUB", issue.htmlUrl()));
      audit.save(new AuditEvent(d.getId(), "IMPORTADA_GITHUB", externalId)); created++;
    }
    return new Dtos.ImportResult(owner + "/" + repo, issues.size(), created, skipped);
  }
  @GetMapping("/audit") public List<AuditEvent> audit(){ return audit.findTop20ByOrderByCreatedAtDesc(); }
  @ExceptionHandler(NoSuchElementException.class)
  public ResponseEntity<Map<String,String>> notFound(NoSuchElementException e){
    return ResponseEntity.status(HttpStatus.NOT_FOUND).body(Map.of("error", e.getMessage())); }
  @ExceptionHandler(IllegalStateException.class)
  public ResponseEntity<Map<String,String>> badGateway(IllegalStateException e){
    return ResponseEntity.status(HttpStatus.BAD_GATEWAY).body(Map.of("error", e.getMessage())); }
}
