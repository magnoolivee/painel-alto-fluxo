package br.com.magnoolivee.deliveryops.api;
import br.com.magnoolivee.deliveryops.domain.*;
import br.com.magnoolivee.deliveryops.service.RiskScoreService;
import jakarta.validation.constraints.*;
import java.time.Instant;
import java.util.List;
import static br.com.magnoolivee.deliveryops.domain.Enums.*;
public final class Dtos {
  private Dtos() {}
  public record CreateDemand(@NotBlank @Size(max=200) String title, @Size(max=2000) String description,
      @NotNull DemandType type, @NotNull Priority priority, String assignee, boolean blocked) {}
  public record DemandView(Long id, String title, String description, DemandType type, DemandStatus status,
      Priority priority, String assignee, String sprint, boolean blocked, String source, String externalUrl,
      Instant createdAt, RiskScoreService.Risk risk) {
    public static DemandView of(Demand d, RiskScoreService.Risk risk) {
      return new DemandView(d.getId(), d.getTitle(), d.getDescription(), d.getType(), d.getStatus(), d.getPriority(),
        d.getAssignee(), d.getSprint() == null ? null : d.getSprint().getName(), d.isBlocked(), d.getSource(),
        d.getExternalUrl(), d.getCreatedAt(), risk);
    }
  }
  public record Dashboard(long total, long open, long criticalIncidents, long blocked, long overloadedQueueDemands,
      List<java.util.Map<String,Object>> byStatus, List<java.util.Map<String,Object>> loadByAssignee,
      List<DemandView> attackFirst) {}
  public record ImportResult(String repository, int received, int created, int skippedDuplicates) {}
}
