package br.com.magnoolivee.deliveryops.domain;
import jakarta.persistence.*;
import java.time.Instant;
import static br.com.magnoolivee.deliveryops.domain.Enums.*;
@Entity @Table(name="demands", uniqueConstraints=@UniqueConstraint(columnNames="external_id"))
public class Demand {
  @Id @GeneratedValue(strategy=GenerationType.IDENTITY) private Long id;
  @Column(nullable=false,length=200) private String title;
  @Column(length=2000) private String description;
  @Enumerated(EnumType.STRING) @Column(nullable=false) private DemandType type;
  @Enumerated(EnumType.STRING) @Column(nullable=false) private DemandStatus status;
  @Enumerated(EnumType.STRING) @Column(nullable=false) private Priority priority;
  private String assignee;
  @ManyToOne(fetch=FetchType.EAGER) @JoinColumn(name="sprint_id") private Sprint sprint;
  private boolean blocked;
  @Column(name="external_id") private String externalId;
  private String source;
  private String externalUrl;
  @Column(nullable=false) private Instant createdAt;
  private Instant updatedAt;
  protected Demand() {}
  public Demand(String title,String description,DemandType type,DemandStatus status,Priority priority,String assignee,Sprint sprint,boolean blocked,String externalId,String source,String externalUrl){
    this.title=title;this.description=description;this.type=type;this.status=status;this.priority=priority;this.assignee=assignee;this.sprint=sprint;this.blocked=blocked;this.externalId=externalId;this.source=source;this.externalUrl=externalUrl;this.createdAt=Instant.now();this.updatedAt=this.createdAt;}
  public void advance(){ status = switch(status){case BACKLOG->DemandStatus.A_FAZER;case A_FAZER->DemandStatus.FAZENDO;case FAZENDO->DemandStatus.REVISAO;case REVISAO,CONCLUIDO->DemandStatus.CONCLUIDO;}; updatedAt=Instant.now(); }
  public Long getId(){return id;} public String getTitle(){return title;} public String getDescription(){return description;}
  public DemandType getType(){return type;} public DemandStatus getStatus(){return status;} public Priority getPriority(){return priority;}
  public String getAssignee(){return assignee;} public Sprint getSprint(){return sprint;} public boolean isBlocked(){return blocked;}
  public String getExternalId(){return externalId;} public String getSource(){return source;} public String getExternalUrl(){return externalUrl;}
  public Instant getCreatedAt(){return createdAt;} public Instant getUpdatedAt(){return updatedAt;}
}
