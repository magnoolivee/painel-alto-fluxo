package br.com.magnoolivee.deliveryops.domain;
import jakarta.persistence.*;
import java.time.Instant;
@Entity @Table(name="audit_events")
public class AuditEvent {
  @Id @GeneratedValue(strategy=GenerationType.IDENTITY) private Long id;
  private Long demandId;
  @Column(nullable=false) private String action;
  @Column(length=1000) private String detail;
  @Column(nullable=false) private Instant createdAt;
  protected AuditEvent() {}
  public AuditEvent(Long demandId,String action,String detail){this.demandId=demandId;this.action=action;this.detail=detail;this.createdAt=Instant.now();}
  public Long getId(){return id;} public Long getDemandId(){return demandId;} public String getAction(){return action;}
  public String getDetail(){return detail;} public Instant getCreatedAt(){return createdAt;}
}
